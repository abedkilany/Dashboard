"""PostgreSQL 17 analytical persistence over the engine-neutral contracts.

The adapter owns only the analytical database. Metadata/authentication stay in
the separately provisioned metadata database. Each operation uses the
non-owner ``dashboard_analytics_app`` role, transaction-local tenant scope,
bounded pages, parameterized values and a fixed table allowlist.
"""

from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timezone
from dataclasses import dataclass
from decimal import Decimal
from datetime import date
from typing import Any, Callable, Protocol

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from dashboard_api.analytics.contracts import (
    AggregateOperation,
    AccessAction,
    AccessGrant,
    AnalyticsAuthorizationPort,
    AnalyticsDataset,
    AnalyticsOperationControl,
    AnalyticsQuery,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    FilterOperator,
    AnalyticsStorageRead,
    AnalyticsStorageWrite,
    AnalyticsCell,
    ContractViolation,
    ContractViolationCode,
    AnalyticsFieldValue,
    StoredAnalyticsRow,
    StorageWriteReceipt,
    assert_authorized,
    assert_operation_active,
)
from dashboard_api.analytics.query import (
    BoundedAnalyticsQueryService,
    QueryCursorCodec,
    QueryExecutionCode,
    QueryExecutionError,
)
from dashboard_api.analytics.sync import (
    IncrementalChangeReader,
    IncrementalSync,
    SourceChangePage,
    SyncChange,
    SyncCheckpoint,
    SyncCommitReceipt,
    SyncCommitRequest,
    SyncFreshness,
    SyncIssue,
    SyncOutcome,
    SyncOperation,
    SyncStorage,
    SyncSourceUnavailable,
)
from dashboard_api.analytics.scalar_serialization import serialize_analytics_scalar
from dashboard_api.analytics.contracts import (
    AnalyticsFieldValue,
    AnalyticsValueState,
    StoredAnalyticsRow,
)
from dashboard_api.connectors.contract import ConnectorError, SourceIdentity
from dashboard_api.connectors.limits import ConnectorLimits
from dashboard_api.connectors.postgresql import PostgresConnector, RowReadRequest
from dashboard_api.security.tenant_authorization import TenantScope


def _dataset_values(dataset: AnalyticsDataset) -> dict[str, Any]:
    return {
        "dataset_id": dataset.dataset_id,
        "source_id": dataset.source_id,
        "source_revision": dataset.source_revision,
        "dataset_revision": dataset.dataset_revision,
    }


def _validate_scope_grant(
    *, scope: TenantScope, grant: AccessGrant, dataset: AnalyticsDataset,
    action: AccessAction,
) -> None:
    if not isinstance(scope, TenantScope) or not isinstance(grant, AccessGrant):
        raise PermissionError("analytics access denied")
    assert_authorized(grant=grant, scope=scope, dataset=dataset, action=action)


class PostgresAnalyticsStore(SyncStorage):
    """Tenant-isolated row store and atomic sync checkpoint implementation."""

    def __init__(self, engine: AsyncEngine, authorization: AnalyticsAuthorizationPort) -> None:
        self._engine = engine
        self._authorization = authorization

    @staticmethod
    async def _set_scope(connection: AsyncConnection, scope: TenantScope) -> None:
        if not isinstance(scope, TenantScope) or not scope.subject:
            raise PermissionError("analytics access denied")
        await connection.execute(text("SET LOCAL ROLE dashboard_analytics_app"))
        await connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(scope.tenant_id)},
        )

    async def _revalidate(
        self, *, scope: TenantScope, grant: AccessGrant, dataset: AnalyticsDataset,
        action: AccessAction, control: AnalyticsOperationControl,
    ) -> None:
        current = await self._authorization.authorize(
            scope=scope, dataset=dataset, action=action, control=control
        )
        _validate_scope_grant(scope=scope, grant=current, dataset=dataset, action=action)
        if (
            current.grant_id != grant.grant_id
            or current.authorization_revision != grant.authorization_revision
        ):
            raise PermissionError("analytics access denied")

    async def load_checkpoint(
        self, *, scope: TenantScope, grant: AccessGrant,
        dataset: AnalyticsDataset, control: AnalyticsOperationControl,
    ) -> SyncCheckpoint | None:
        _validate_scope_grant(scope=scope, grant=grant, dataset=dataset, action=AccessAction.WRITE_ANALYTICAL)
        assert_operation_active(control)
        async with self._engine.begin() as connection:
            await self._set_scope(connection, scope)
            await self._revalidate(scope=scope, grant=grant, dataset=dataset, action=AccessAction.WRITE_ANALYTICAL, control=control)
            row = (await connection.execute(
                text("""SELECT checkpoint FROM dashboard_analytics.sync_checkpoints
                    WHERE tenant_id=:tenant_id AND dataset_id=:dataset_id
                    AND source_revision=:source_revision AND dataset_revision=:dataset_revision"""),
                {"tenant_id": scope.tenant_id, **_dataset_values(dataset)},
            )).scalar_one_or_none()
        if row is None:
            return None
        return SyncCheckpoint.model_validate(row)

    async def read_sync_status(
        self, *, scope: TenantScope, dataset: AnalyticsDataset,
        control: AnalyticsOperationControl,
    ) -> SyncOutcome:
        """Read the durable tenant-scoped checkpoint without claiming freshness."""
        grant = await self._authorization.authorize(
            scope=scope, dataset=dataset, action=AccessAction.READ, control=control
        )
        _validate_scope_grant(scope=scope, grant=grant, dataset=dataset, action=AccessAction.READ)
        async with self._engine.begin() as connection:
            await self._set_scope(connection, scope)
            await self._revalidate(
                scope=scope, grant=grant, dataset=dataset,
                action=AccessAction.READ, control=control,
            )
            row = (await connection.execute(text("""SELECT checkpoint
                FROM dashboard_analytics.sync_checkpoints
                WHERE tenant_id=:tenant_id AND dataset_id=:dataset_id
                AND source_revision=:source_revision AND dataset_revision=:dataset_revision"""), {
                "tenant_id": scope.tenant_id, **_dataset_values(dataset),
            })).scalar_one_or_none()
        if row is None:
            raise LookupError("sync status not found")
        checkpoint = SyncCheckpoint.model_validate(row)
        is_fresh = checkpoint.fresh_source_as_of is not None
        return SyncOutcome(
            dataset=dataset,
            freshness=SyncFreshness.CURRENT if is_fresh else SyncFreshness.UNAVAILABLE,
            checkpoint=checkpoint,
            applied_changes=0,
            issue=None if is_fresh else SyncIssue.SOURCE_UNAVAILABLE,
        )

    async def commit_batch(
        self, *, scope: TenantScope, grant: AccessGrant,
        request: SyncCommitRequest, control: AnalyticsOperationControl,
    ) -> SyncCommitReceipt:
        _validate_scope_grant(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.WRITE_ANALYTICAL)
        assert_operation_active(control)
        values = _dataset_values(request.dataset)
        if len(request.changes) > control.limits.max_rows:
            raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)
        encoded_change_bytes = sum(
            len(change.model_dump_json().encode("utf-8")) for change in request.changes
        )
        if encoded_change_bytes > control.limits.max_bytes:
            raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)
        fingerprint = hashlib.sha256(request.model_dump_json().encode()).hexdigest()
        async with self._engine.begin() as connection:
            await self._set_scope(connection, scope)
            await self._revalidate(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.WRITE_ANALYTICAL, control=control)
            await connection.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_key, 0))"), {
                "lock_key": f"{scope.tenant_id}:{request.idempotency_key}"
            })
            existing = (await connection.execute(
                text("""SELECT request_fingerprint, receipt FROM dashboard_analytics.sync_receipts
                    WHERE tenant_id=:tenant_id AND idempotency_key=:key"""),
                {"tenant_id": scope.tenant_id, "key": request.idempotency_key},
            )).mappings().one_or_none()
            if existing is not None:
                if existing["request_fingerprint"] != fingerprint:
                    raise ValueError("idempotency key reused with a different request")
                prior = SyncCommitReceipt.model_validate(existing["receipt"])
                return prior.model_copy(update={"duplicate": True, "applied_changes": 0})

            current = (await connection.execute(
                text("""SELECT last_sequence, checkpoint FROM dashboard_analytics.sync_checkpoints
                    WHERE tenant_id=:tenant_id AND dataset_id=:dataset_id
                    AND source_revision=:source_revision AND dataset_revision=:dataset_revision
                    FOR UPDATE"""),
                {"tenant_id": scope.tenant_id, **values},
            )).mappings().one_or_none()
            current_sequence = int(current["last_sequence"]) if current else 0
            if current_sequence != request.expected_sequence:
                raise ValueError("sync checkpoint compare-and-set failed")

            for change in request.changes:
                assert_operation_active(control)
                if change.operation.value == "delete":
                    await connection.execute(text("""DELETE FROM dashboard_analytics.rows
                        WHERE tenant_id=:tenant_id AND dataset_id=:dataset_id
                        AND source_revision=:source_revision AND dataset_revision=:dataset_revision
                        AND row_id=:row_id"""), {
                        "tenant_id": scope.tenant_id, **values, "row_id": change.row_id,
                    })
                else:
                    fields = [field.model_dump(mode="json") for field in change.row.fields]
                    await connection.execute(text("""INSERT INTO dashboard_analytics.rows
                        (tenant_id,dataset_id,source_id,source_revision,dataset_revision,row_id,fields,updated_at)
                        VALUES (:tenant_id,:dataset_id,:source_id,:source_revision,:dataset_revision,:row_id,
                            CAST(:fields AS jsonb),:updated_at)
                        ON CONFLICT (tenant_id,dataset_id,source_revision,dataset_revision,row_id)
                        DO UPDATE SET fields=EXCLUDED.fields, updated_at=EXCLUDED.updated_at"""), {
                        "tenant_id": scope.tenant_id, **values, "row_id": change.row_id,
                        "fields": json.dumps(fields, separators=(",", ":")),
                        "updated_at": request.committed_at,
                    })

            prior_checkpoint = SyncCheckpoint.model_validate(current["checkpoint"]) if current else None
            complete = request.next_sequence == request.source_watermark
            checkpoint = SyncCheckpoint(
                dataset=request.dataset,
                last_sequence=request.next_sequence,
                observed_source_as_of=request.source_as_of,
                complete_through_sequence=request.next_sequence if complete else (
                    prior_checkpoint.complete_through_sequence if prior_checkpoint else 0
                ),
                fresh_source_as_of=request.source_as_of if complete else (
                    prior_checkpoint.fresh_source_as_of if prior_checkpoint else None
                ),
                fresh_committed_at=request.committed_at if complete else (
                    prior_checkpoint.fresh_committed_at if prior_checkpoint else None
                ),
            )
            checkpoint_json = checkpoint.model_dump(mode="json")
            await connection.execute(text("""INSERT INTO dashboard_analytics.sync_checkpoints
                (tenant_id,dataset_id,source_id,source_revision,dataset_revision,last_sequence,checkpoint,updated_at)
                VALUES (:tenant_id,:dataset_id,:source_id,:source_revision,:dataset_revision,:last_sequence,
                    CAST(:checkpoint AS jsonb),:updated_at)
                ON CONFLICT (tenant_id,dataset_id,source_revision,dataset_revision)
                DO UPDATE SET last_sequence=EXCLUDED.last_sequence, checkpoint=EXCLUDED.checkpoint,
                    updated_at=EXCLUDED.updated_at"""), {
                "tenant_id": scope.tenant_id, **values,
                "last_sequence": request.next_sequence,
                "checkpoint": json.dumps(checkpoint_json, separators=(",", ":")),
                "updated_at": request.committed_at,
            })
            receipt = SyncCommitReceipt(
                checkpoint=checkpoint,
                processed_changes=len(request.changes),
                applied_changes=len(request.changes),
                duplicate=False,
            )
            await connection.execute(text("""INSERT INTO dashboard_analytics.sync_receipts
                (tenant_id,idempotency_key,request_fingerprint,receipt)
                VALUES (:tenant_id,:key,:fingerprint,CAST(:receipt AS jsonb))"""), {
                "tenant_id": scope.tenant_id,
                "key": request.idempotency_key,
                "fingerprint": fingerprint,
                "receipt": receipt.model_dump_json(),
            })
            await self._revalidate(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.WRITE_ANALYTICAL, control=control)
            assert_operation_active(control)
        return receipt

    async def read_page(
        self, *, scope: TenantScope, grant: AccessGrant,
        request: AnalyticsStorageRead, control: AnalyticsOperationControl,
    ) -> AnalyticsQueryPage:
        _validate_scope_grant(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.READ)
        assert_operation_active(control)
        cursor = _decode_row_cursor(request.cursor)
        await self._revalidate(
            scope=scope, grant=grant, dataset=request.dataset,
            action=AccessAction.READ, control=control,
        )
        rows, next_cursor, as_of = await self._read_rows(
            scope=scope, dataset=request.dataset, field_ids=request.field_ids,
            page_size=request.page_size, cursor=cursor, control=control,
        )
        if len(rows) > control.limits.max_rows:
            raise ContractViolation(ContractViolationCode.RESULT_LIMIT)
        page = AnalyticsQueryPage(
            dataset=request.dataset,
            columns=request.field_ids,
            rows=rows,
            status=AnalyticsQueryStatus.COMPLETE,
            next_cursor=next_cursor,
            encoded_bytes=0,
            as_of=as_of,
        )
        page = page.model_copy(update={"encoded_bytes": page.canonical_payload_bytes()})
        if page.encoded_bytes > control.limits.max_bytes:
            raise ContractViolation(ContractViolationCode.RESULT_LIMIT)
        return page

    async def write_batch(
        self, *, scope: TenantScope, grant: AccessGrant,
        request: AnalyticsStorageWrite, control: AnalyticsOperationControl,
    ) -> StorageWriteReceipt:
        _validate_scope_grant(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.WRITE_ANALYTICAL)
        assert_operation_active(control)
        if len(request.rows) > control.limits.max_rows:
            raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)
        encoded_rows = sum(len(row.model_dump_json().encode("utf-8")) for row in request.rows)
        if encoded_rows > control.limits.max_bytes:
            raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)
        async with self._engine.begin() as connection:
            await self._set_scope(connection, scope)
            await self._revalidate(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.WRITE_ANALYTICAL, control=control)
            for row in request.rows:
                assert_operation_active(control)
                await connection.execute(text("""INSERT INTO dashboard_analytics.rows
                    (tenant_id,dataset_id,source_id,source_revision,dataset_revision,row_id,fields)
                    VALUES (:tenant_id,:dataset_id,:source_id,:source_revision,:dataset_revision,:row_id,
                        CAST(:fields AS jsonb))
                    ON CONFLICT (tenant_id,dataset_id,source_revision,dataset_revision,row_id)
                    DO UPDATE SET fields=EXCLUDED.fields,updated_at=now()"""), {
                    "tenant_id": scope.tenant_id, **_dataset_values(request.dataset),
                    "row_id": row.row_id,
                    "fields": json.dumps([field.model_dump(mode="json") for field in row.fields], separators=(",", ":")),
                })
            assert_operation_active(control)
        return StorageWriteReceipt(dataset=request.dataset, stored_rows=len(request.rows))

    async def _read_rows(
        self, *, scope: TenantScope, dataset: AnalyticsDataset,
        field_ids: tuple[str, ...], page_size: int, cursor: str | None,
        control: AnalyticsOperationControl,
    ) -> tuple[tuple[StoredAnalyticsRow, ...], str | None, datetime]:
        query = """SELECT row_id,fields,updated_at FROM dashboard_analytics.rows
            WHERE tenant_id=:tenant_id AND dataset_id=:dataset_id AND source_revision=:source_revision
            AND dataset_revision=:dataset_revision AND (:after IS NULL OR row_id > :after)
            ORDER BY row_id ASC LIMIT :limit"""
        async with self._engine.begin() as connection:
            await self._set_scope(connection, scope)
            result = (await connection.execute(text(query), {
                "tenant_id": scope.tenant_id,
                **_dataset_values(dataset),
                "after": cursor,
                "limit": page_size + 1,
            })).mappings().all()
        assert_operation_active(control)
        has_more = len(result) > page_size
        selected = result[:page_size]
        rows: list[StoredAnalyticsRow] = []
        for row in selected:
            stored = {item["field_id"]: item["cell"] for item in row["fields"]}
            fields = tuple(
                AnalyticsFieldValue(
                    field_id=field_id,
                    cell=AnalyticsCell.model_validate(stored.get(field_id, {"state": "missing"})),
                )
                for field_id in field_ids
            )
            rows.append(StoredAnalyticsRow(row_id=row["row_id"], fields=fields))
        next_cursor = _encode_row_cursor(selected[-1]["row_id"]) if has_more and selected else None
        as_of = max((row["updated_at"] for row in selected), default=datetime.now(timezone.utc))
        if as_of.tzinfo is None:
            as_of = as_of.replace(tzinfo=timezone.utc)
        return tuple(rows), next_cursor, as_of


class PostgresAnalyticsQueryExecutor:
    """Bounded structured queries using fixed JSONB expressions and bound values."""

    def __init__(self, store: PostgresAnalyticsStore) -> None:
        self._store = store

    async def execute(
        self, *, scope: TenantScope, grant: AccessGrant,
        request: AnalyticsQuery, control: AnalyticsOperationControl,
    ) -> AnalyticsQueryPage:
        _validate_scope_grant(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.QUERY)
        assert_operation_active(control)
        if any(item.operation not in {
            AggregateOperation.COUNT, AggregateOperation.SUM, AggregateOperation.AVERAGE,
        } for item in request.aggregates):
            raise QueryExecutionError(QueryExecutionCode.EXECUTION_UNAVAILABLE)
        offset = _decode_offset_cursor(request.cursor)
        if offset > control.limits.max_rows:
            raise QueryExecutionError(QueryExecutionCode.INVALID_CURSOR)

        projection: list[str] = []
        params: dict[str, Any] = {
            "tenant_id": scope.tenant_id,
            **_dataset_values(request.dataset),
        }
        aliases: dict[str, str] = {}
        for index, field_id in enumerate(request.field_ids):
            key = f"project_field_{index}"
            params[key] = field_id
            projection.append(
                f"(SELECT e->'cell' FROM jsonb_array_elements(r.fields) AS e "
                f"WHERE e->>'field_id' = :{key}) AS v{index}"
            )
            aliases[field_id] = f"v{index}"

        for index, aggregate in enumerate(request.aggregates):
            alias_index = len(request.field_ids) + index
            if aggregate.operation is AggregateOperation.COUNT and aggregate.field_id is None:
                expression = "COUNT(*)"
            else:
                field_id = aggregate.field_id
                if field_id is None:
                    raise QueryExecutionError(QueryExecutionCode.EXECUTION_UNAVAILABLE)
                key = f"aggregate_field_{index}"
                params[key] = field_id
                cell = (
                    f"(SELECT e->'cell' FROM jsonb_array_elements(r.fields) AS e "
                    f"WHERE e->>'field_id' = :{key})"
                )
                valid = f"{cell}->>'state' = 'value'"
                scalar = _unwrapped_scalar_json(cell)
                if aggregate.operation is AggregateOperation.COUNT:
                    expression = f"COUNT(*) FILTER (WHERE {valid})"
                else:
                    value = f"({scalar} #>> '{{}}')::numeric"
                    operation = "SUM" if aggregate.operation is AggregateOperation.SUM else "AVG"
                    expression = f"{operation}({value}) FILTER (WHERE {valid})"
            projection.append(f"{expression} AS v{alias_index}")
            aliases[aggregate.output_id] = f"v{alias_index}"

        predicates = [
            "r.tenant_id = :tenant_id",
            "r.dataset_id = :dataset_id",
            "r.source_revision = :source_revision",
            "r.dataset_revision = :dataset_revision",
        ]
        allowed = {
            FilterOperator.EQ: "=", FilterOperator.NE: "<>",
            FilterOperator.LT: "<", FilterOperator.LTE: "<=",
            FilterOperator.GT: ">", FilterOperator.GTE: ">=",
        }
        for index, comparison in enumerate(request.filters):
            field_key = f"filter_field_{index}"
            params[field_key] = comparison.field_id
            cell = (
                f"(SELECT e->'cell' FROM jsonb_array_elements(r.fields) AS e "
                f"WHERE e->>'field_id' = :{field_key})"
            )
            if comparison.operator is FilterOperator.IS_NULL:
                predicates.append(f"({cell}->>'state' = 'null')")
                continue
            if comparison.operator is FilterOperator.IS_NOT_NULL:
                predicates.append(f"({cell}->>'state' = 'value')")
                continue
            predicates.append(f"({cell}->>'state' = 'value')")
            if comparison.operator in {FilterOperator.IN, FilterOperator.NOT_IN}:
                if not isinstance(comparison.operand, tuple) or not comparison.operand:
                    raise QueryExecutionError(QueryExecutionCode.EXECUTION_UNAVAILABLE)
                slots = []
                for value_index, value in enumerate(comparison.operand):
                    value_key = f"filter_value_{index}_{value_index}"
                    params[value_key] = json.dumps(serialize_analytics_scalar(value), separators=(",", ":"))
                    slots.append(f"CAST(:{value_key} AS jsonb)")
                operator = "NOT IN" if comparison.operator is FilterOperator.NOT_IN else "IN"
                predicates.append(f"{cell}->'value' {operator} ({', '.join(slots)})")
                continue
            operator = allowed.get(comparison.operator)
            if operator is None:
                raise QueryExecutionError(QueryExecutionCode.EXECUTION_UNAVAILABLE)
            value_key = f"filter_value_{index}"
            if comparison.operand is None:
                raise QueryExecutionError(QueryExecutionCode.EXECUTION_UNAVAILABLE)
            params[value_key] = json.dumps(serialize_analytics_scalar(comparison.operand), separators=(",", ":"))
            if comparison.operator in {FilterOperator.EQ, FilterOperator.NE}:
                predicates.append(f"{cell}->'value' {operator} CAST(:{value_key} AS jsonb)")
            else:
                if isinstance(comparison.operand, bool):
                    cast = "boolean"
                elif isinstance(comparison.operand, (int, float, Decimal)):
                    cast = "numeric"
                else:
                    cast = "text"
                predicates.append(
                    f"({_unwrapped_scalar_json(cell)} #>> '{{}}')::{cast} {operator} "
                    f"((CAST(:{value_key} AS jsonb)->>'value')::{cast})"
                )

        group_by = ""
        selected = ",".join(projection)
        aggregate_query = bool(request.aggregates)
        if aggregate_query:
            group_exprs = []
            for index, field_id in enumerate(request.group_by):
                key = f"group_field_{index}"
                params[key] = field_id
                group_exprs.append(
                    f"(SELECT e->'cell' FROM jsonb_array_elements(r.fields) AS e "
                    f"WHERE e->>'field_id' = :{key})"
                )
            if group_exprs:
                group_by = " GROUP BY " + ",".join(group_exprs)
        else:
            selected += ",r.row_id AS tie_id"

        order_parts = []
        for sort in request.order_by:
            alias = aliases.get(sort.field_id)
            if alias is None:
                raise QueryExecutionError(QueryExecutionCode.EXECUTION_UNAVAILABLE)
            order_parts.append(f"{alias} {'ASC' if sort.direction.value == 'asc' else 'DESC'}")
        order_parts.append("tie_id ASC")
        order = ",".join(order_parts)
        if aggregate_query:
            tie_alias = "MIN(r.row_id) AS tie_id"
            selected += "," + tie_alias
            selected += ",MAX(r.updated_at) AS snapshot_at"
        else:
            selected += ",r.updated_at AS snapshot_at"
        params.update({
            "limit": min(request.page_size, control.limits.max_page_size) + 1,
            "offset": offset,
        })
        sql = (
            "SELECT " + selected + " FROM dashboard_analytics.rows AS r WHERE "
            + " AND ".join(predicates) + group_by
            + " ORDER BY " + order + " LIMIT :limit OFFSET :offset"
        )
        async with self._store._engine.begin() as connection:
            await self._store._set_scope(connection, scope)
            await self._store._revalidate(scope=scope, grant=grant, dataset=request.dataset, action=AccessAction.QUERY, control=control)
            result = (await connection.execute(text(sql), params)).mappings().all()
        assert_operation_active(control)
        page_size = min(request.page_size, control.limits.max_page_size)
        has_more = len(result) > page_size
        selected_rows = result[:page_size]
        output_columns = (*request.field_ids, *(item.output_id for item in request.aggregates))
        output: list[StoredAnalyticsRow] = []
        for row_index, result_row in enumerate(selected_rows):
            field_values = []
            for index, field_id in enumerate(request.field_ids):
                cell = result_row.get(f"v{index}")
                field_values.append(AnalyticsFieldValue(
                    field_id=field_id,
                    cell=AnalyticsCell.model_validate(cell or {"state": "missing"}),
                ))
            for index, aggregate in enumerate(request.aggregates):
                raw_value = result_row.get(f"v{len(request.field_ids) + index}")
                cell = AnalyticsCell.model_validate({"state": "null"}) if raw_value is None else AnalyticsCell.present(raw_value)
                field_values.append(AnalyticsFieldValue(field_id=aggregate.output_id, cell=cell))
            tie_id = result_row.get("tie_id")
            row_id = str(tie_id) if tie_id else f"aggregate-{offset + row_index}"
            output.append(StoredAnalyticsRow(row_id=row_id, fields=tuple(field_values)))
        next_cursor = _encode_offset_cursor(offset + page_size) if has_more else None
        snapshot_values = [row.get("snapshot_at") for row in selected_rows if row.get("snapshot_at")]
        as_of = max(snapshot_values) if snapshot_values else datetime.now(timezone.utc)
        if as_of.tzinfo is None:
            as_of = as_of.replace(tzinfo=timezone.utc)
        page = AnalyticsQueryPage(
            dataset=request.dataset,
            columns=output_columns,
            rows=tuple(output),
            status=AnalyticsQueryStatus.COMPLETE,
            next_cursor=next_cursor,
            encoded_bytes=0,
            as_of=as_of,
        )
        page = page.model_copy(update={"encoded_bytes": page.canonical_payload_bytes()})
        if page.encoded_bytes > control.limits.max_bytes or len(page.rows) > control.limits.max_rows:
            raise ContractViolation(ContractViolationCode.RESULT_LIMIT)
        return page


@dataclass(frozen=True, slots=True)
class MappedDatasetSource:
    """Live server-resolved source and approved field binding for one dataset."""
    dataset: AnalyticsDataset
    source: SourceIdentity
    schema_name: str
    table_name: str
    source_columns_by_field: tuple[tuple[str, str], ...]
    unique_key: tuple[str, ...]


class MappedDatasetResolver(Protocol):
    async def resolve_approved_dataset(
        self, *, scope: TenantScope, dataset: AnalyticsDataset
    ) -> MappedDatasetSource | None: ...


class PostgresSnapshotChangeReader(IncrementalChangeReader):
    """Read a bounded, ordered snapshot through the authorized PG connector.

    This provides the first static synthetic pilot load. The current connector
    does not expose a source change-log capability, so this reader does not
    claim CDC or detect in-place updates/deletes after the initial snapshot.
    Current source authorization and secret resolution are rechecked by the
    injected resolver and ``PostgresConnector`` on every page.
    """

    def __init__(
        self, *, datasets: MappedDatasetResolver,
        connectors: Callable[..., PostgresConnector],
    ) -> None:
        self._datasets = datasets
        self._connectors = connectors

    async def read_changes(
        self, *, scope: TenantScope, dataset: AnalyticsDataset,
        after_sequence: int, limit: int, control: AnalyticsOperationControl,
    ) -> SourceChangePage:
        import asyncio

        if (
            not isinstance(scope, TenantScope)
            or type(after_sequence) is not int
            or after_sequence < 0
            or type(limit) is not int
            or not 1 <= limit <= 1_000
        ):
            raise SyncSourceUnavailable
        binding = await self._datasets.resolve_approved_dataset(scope=scope, dataset=dataset)
        if binding is None or binding.dataset != dataset:
            raise PermissionError("approved dataset access denied")
        mapped_columns = tuple(source_name for _, source_name in binding.source_columns_by_field)
        columns = tuple(dict.fromkeys((*binding.unique_key, *mapped_columns)))
        if not columns or not binding.unique_key or not binding.source_columns_by_field:
            raise SyncSourceUnavailable
        if len(binding.source_columns_by_field) > control.limits.max_fields:
            raise SyncSourceUnavailable
        request = RowReadRequest(
            schema_name=binding.schema_name,
            table_name=binding.table_name,
            columns=columns,
        )
        connector = self._connectors(
            scope=scope,
            source_id=binding.source.source_id,
            source_revision=dataset.source_revision,
        )
        limits = ConnectorLimits(
            deadline_seconds=min(control.limits.deadline_seconds, 10),
            max_rows=min(control.limits.max_rows, 10_000),
            max_result_bytes=min(control.limits.max_bytes, 10 * 1024 * 1024),
            page_size=min(max(limit, 1), 1_000),
        )
        started = asyncio.get_running_loop().time()
        offset_token: str | None = None
        all_rows: list[dict[str, object]] = []
        try:
            while True:
                assert_operation_active(control)
                if asyncio.get_running_loop().time() - started >= control.limits.deadline_seconds:
                    raise SyncSourceUnavailable
                page = await connector.read_page(
                    binding.source,
                    scope=scope,
                    source_revision=dataset.source_revision,
                    query=request,
                    page_token=offset_token,
                    limits=limits,
                )
                all_rows.extend(dict(row) for row in page.rows)
                if len(all_rows) > limits.max_rows:
                    raise SyncSourceUnavailable
                offset_token = page.next_page_token
                if offset_token is None:
                    break
        except ConnectorError as error:
            if error.code.value == "CONNECTOR_PERMISSION_DENIED":
                raise PermissionError("source access denied") from None
            raise SyncSourceUnavailable from None

        if after_sequence > len(all_rows):
            # A shrink would imply missing tombstones; refuse to advance a
            # complete watermark or present the old snapshot as current.
            raise SyncSourceUnavailable
        source_as_of = datetime.now(timezone.utc)
        selected = all_rows[after_sequence : after_sequence + limit]
        changes: list[SyncChange] = []
        for index, values in enumerate(selected, start=after_sequence + 1):
            try:
                natural_key = [values[column] for column in binding.unique_key]
                row_material = json.dumps(natural_key, sort_keys=True, separators=(",", ":"), default=str)
                row_id = "r_" + hashlib.sha256(row_material.encode("utf-8")).hexdigest()
                fields = []
                for target_field_id, source_column in binding.source_columns_by_field:
                    value = values[source_column]
                    cell = (
                        AnalyticsCell(state=AnalyticsValueState.NULL)
                        if value is None
                        else AnalyticsCell.present(value)
                    )
                    fields.append(AnalyticsFieldValue(field_id=target_field_id, cell=cell))
                stored = StoredAnalyticsRow(row_id=row_id, fields=tuple(fields))
            except Exception:
                raise SyncSourceUnavailable from None
            changes.append(SyncChange(
                sequence=index,
                event_id=f"pg-snapshot:{dataset.source_revision}:{index}",
                operation=SyncOperation.UPSERT,
                row_id=row_id,
                row=stored,
            ))
        next_sequence = after_sequence + len(changes)
        watermark = len(all_rows)
        return SourceChangePage(
            dataset=dataset,
            after_sequence=after_sequence,
            next_sequence=next_sequence,
            source_watermark=watermark,
            source_as_of=source_as_of,
            changes=tuple(changes),
            has_more=next_sequence < watermark,
        )


def _encode_row_cursor(row_id: str) -> str:
    return "r1." + base64.urlsafe_b64encode(row_id.encode("utf-8")).decode("ascii").rstrip("=")


def _unwrapped_scalar_json(cell_expression: str) -> str:
    """Return the canonical scalar JSONB stored inside the tagged wire value."""
    value = f"{cell_expression}->'value'"
    return (
        f"CASE WHEN jsonb_typeof({value})='object' AND {value} ? '$scalar' "
        f"THEN {value}->'value' ELSE {value} END"
    )


def _decode_row_cursor(cursor: str | None) -> str | None:
    if cursor is None:
        return None
    try:
        if not cursor.startswith("r1.") or len(cursor) > 512:
            raise ValueError
        encoded = cursor[3:]
        raw = base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
        row_id = raw.decode("utf-8")
        if not row_id or len(row_id) > 128:
            raise ValueError
        return row_id
    except (ValueError, UnicodeDecodeError):
        raise QueryExecutionError(QueryExecutionCode.INVALID_CURSOR) from None


def _encode_offset_cursor(offset: int) -> str:
    return "o1." + base64.urlsafe_b64encode(str(offset).encode("ascii")).decode("ascii").rstrip("=")


def _decode_offset_cursor(cursor: str | None) -> int:
    if cursor is None:
        return 0
    try:
        if not cursor.startswith("o1.") or len(cursor) > 64:
            raise ValueError
        encoded = cursor[3:]
        value = int(base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True).decode("ascii"))
        if value < 0:
            raise ValueError
        return value
    except (ValueError, UnicodeDecodeError):
        raise QueryExecutionError(QueryExecutionCode.INVALID_CURSOR) from None


def create_postgres_analytics_components(
    *, database_url: str, authorization: AnalyticsAuthorizationPort,
    source: IncrementalChangeReader, cursor_key: bytes,
    max_concurrent_per_tenant: int = 4,
    max_concurrent_per_source: int = 2,
    max_concurrent_total: int = 16,
) -> tuple[PostgresAnalyticsStore, IncrementalSync, BoundedAnalyticsQueryService, AsyncEngine]:
    """Compose engine-neutral sync/query services over a dedicated PG 17 DB.

    ``source`` is a server-composed, read-only reader which resolves its secret
    reference under tenant/source/revision policy. It is intentionally injected
    rather than constructing a source connector from client input.
    """
    if make_url(database_url).drivername != "postgresql+psycopg":
        raise ValueError("analytical storage requires a PostgreSQL psycopg URL")
    engine = create_async_engine(database_url, pool_pre_ping=True)
    store = PostgresAnalyticsStore(engine, authorization)
    sync = IncrementalSync(authorization=authorization, source=source, storage=store)
    query = BoundedAnalyticsQueryService(
        authorization=authorization,
        executor=PostgresAnalyticsQueryExecutor(store),
        cursors=QueryCursorCodec(key=cursor_key),
        max_concurrent_per_tenant=max_concurrent_per_tenant,
        max_concurrent_per_source=max_concurrent_per_source,
        max_concurrent_total=max_concurrent_total,
    )
    return store, sync, query, engine
