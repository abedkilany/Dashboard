"""Synthetic contract coverage for engine-neutral analytics ports."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import (
    AggregateField,
    AggregateOperation,
    AccessAction,
    AccessGrant,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    AnalyticsQuery,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    AuthorizationDenied,
    ContractViolation,
    ContractViolationCode,
    FieldComparison,
    FilterOperator,
    QueryIssue,
    SortField,
    OrderDirection,
    StoredAnalyticsRow,
    assert_authorized,
    assert_operation_active,
    validate_query_page,
    validate_query_request,
    validate_storage_read,
    validate_storage_write,
    validate_storage_write_receipt,
    AnalyticsStorageRead,
    AnalyticsStorageWrite,
    StorageWriteReceipt,
)
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_A = TenantScope(tenant_id=UUID(int=1), subject="synthetic-user-a")
TENANT_B = TenantScope(tenant_id=UUID(int=2), subject="synthetic-user-b")
DATASET_A = AnalyticsDataset(
    dataset_id="dataset-a",
    source_id="source-a",
    source_revision=3,
    dataset_revision=7,
)


def limits(**overrides: object) -> AnalyticsOperationLimits:
    """Small fixture bounds are test values, not approved performance targets."""
    values: dict[str, object] = {
        "deadline_seconds": 2.0,
        "max_rows": 4,
        "max_bytes": 512,
        "max_page_size": 2,
        "max_fields": 3,
        "max_filters": 2,
    }
    values.update(overrides)
    return AnalyticsOperationLimits(**values)


def control(*, cancelled: bool = False, **limit_overrides: object) -> AnalyticsOperationControl:
    signal = asyncio.Event()
    if cancelled:
        signal.set()
    return AnalyticsOperationControl(limits=limits(**limit_overrides), cancellation=signal)


def grant(
    *,
    scope: TenantScope = TENANT_A,
    dataset: AnalyticsDataset = DATASET_A,
    actions: frozenset[AccessAction] = frozenset(
        {AccessAction.READ, AccessAction.QUERY, AccessAction.WRITE_ANALYTICAL}
    ),
) -> AccessGrant:
    return AccessGrant(
        scope=scope,
        dataset=dataset,
        actions=actions,
        grant_id="grant-a",
        authorization_revision=1,
    )


def query(*, page_size: int = 2, filters: tuple[FieldComparison, ...] = ()) -> AnalyticsQuery:
    return AnalyticsQuery(
        dataset=DATASET_A,
        field_ids=("metric-a", "metric-b"),
        filters=filters,
        order_by=(SortField(field_id="metric-a", direction=OrderDirection.ASC),),
        page_size=page_size,
    )


def row(row_id: str, *, first: AnalyticsCell | None = None) -> StoredAnalyticsRow:
    return StoredAnalyticsRow(
        row_id=row_id,
        fields=(
            AnalyticsFieldValue(field_id="metric-a", cell=first or AnalyticsCell.present(0)),
            AnalyticsFieldValue(field_id="metric-b", cell=AnalyticsCell(state=AnalyticsValueState.NULL)),
        ),
    )


def page(
    *,
    rows: tuple[StoredAnalyticsRow, ...] = (),
    status: AnalyticsQueryStatus = AnalyticsQueryStatus.COMPLETE,
    issues: tuple[QueryIssue, ...] = (),
    dataset: AnalyticsDataset = DATASET_A,
) -> AnalyticsQueryPage:
    result = AnalyticsQueryPage(
        dataset=dataset,
        columns=("metric-a", "metric-b"),
        rows=rows,
        status=status,
        issues=issues,
        encoded_bytes=0,
        as_of=datetime(2026, 12, 5, tzinfo=timezone.utc),
    )
    return result.model_copy(update={"encoded_bytes": result.canonical_payload_bytes()})


def test_value_states_keep_zero_null_missing_stale_unavailable_and_unsupported_distinct() -> None:
    zero = AnalyticsCell.present(0)
    false_value = AnalyticsCell.present(False)
    null = AnalyticsCell(state=AnalyticsValueState.NULL)
    missing = AnalyticsCell(state=AnalyticsValueState.MISSING)
    stale = AnalyticsCell(
        state=AnalyticsValueState.STALE,
        value=0,
        issue=QueryIssue.SOURCE_STALE,
        observed_at=datetime(2026, 12, 4, tzinfo=timezone.utc),
    )
    unavailable = AnalyticsCell(
        state=AnalyticsValueState.UNAVAILABLE,
        issue=QueryIssue.SOURCE_UNAVAILABLE,
    )
    unsupported = AnalyticsCell(
        state=AnalyticsValueState.UNSUPPORTED,
        issue=QueryIssue.UNSUPPORTED_CAPABILITY,
    )

    assert zero.state is AnalyticsValueState.VALUE and zero.value == 0
    assert false_value.state is AnalyticsValueState.VALUE and false_value.value is False
    assert null.state is AnalyticsValueState.NULL and null.value is None
    assert missing.state is AnalyticsValueState.MISSING and missing.value is None
    assert stale.state is AnalyticsValueState.STALE and stale.value == 0
    assert unavailable.state is AnalyticsValueState.UNAVAILABLE
    assert unsupported.state is AnalyticsValueState.UNSUPPORTED
    assert len({zero.state, null.state, missing.state, stale.state, unavailable.state, unsupported.state}) == 6


@pytest.mark.parametrize(
    ("state", "value", "issue"),
    [
        (AnalyticsValueState.VALUE, None, None),
        (AnalyticsValueState.MISSING, 0, None),
        (AnalyticsValueState.NULL, False, None),
        (AnalyticsValueState.UNAVAILABLE, 1, QueryIssue.SOURCE_UNAVAILABLE),
        (AnalyticsValueState.UNAVAILABLE, None, None),
        (AnalyticsValueState.UNSUPPORTED, None, QueryIssue.SOURCE_UNAVAILABLE),
        (AnalyticsValueState.STALE, 0, None),
    ],
)
def test_value_state_rejects_ambiguous_scalar_combinations(
    state: AnalyticsValueState,
    value: object,
    issue: QueryIssue | None,
) -> None:
    with pytest.raises(ValidationError):
        AnalyticsCell(state=state, value=value, issue=issue)


def test_non_finite_numeric_values_are_rejected() -> None:
    with pytest.raises(ValidationError):
        AnalyticsCell.present(float("nan"))
    with pytest.raises(ValidationError):
        AnalyticsCell.present(float("inf"))
    with pytest.raises(ValidationError):
        AnalyticsCell(
            state=AnalyticsValueState.STALE,
            value=1,
            observed_at=datetime(2026, 12, 5),
        )


def test_grant_is_bound_to_tenant_exact_dataset_revision_and_action() -> None:
    authorized = grant()
    assert_authorized(
        grant=authorized,
        scope=TENANT_A,
        dataset=DATASET_A,
        action=AccessAction.QUERY,
    )

    with pytest.raises(AuthorizationDenied, match="ANALYTICS_ACCESS_DENIED"):
        assert_authorized(
            grant=authorized,
            scope=TENANT_B,
            dataset=DATASET_A,
            action=AccessAction.QUERY,
        )

    newer_source = DATASET_A.model_copy(update={"source_revision": 4})
    with pytest.raises(AuthorizationDenied):
        assert_authorized(
            grant=authorized,
            scope=TENANT_A,
            dataset=newer_source,
            action=AccessAction.QUERY,
        )

    read_only = grant(actions=frozenset({AccessAction.READ}))
    with pytest.raises(AuthorizationDenied):
        assert_authorized(
            grant=read_only,
            scope=TENANT_A,
            dataset=DATASET_A,
            action=AccessAction.WRITE_ANALYTICAL,
        )
    with pytest.raises(AuthorizationDenied):
        validate_query_request(
            scope=TENANT_A,
            grant=read_only,
            request=query(),
            control=control(),
        )


def test_structured_query_rejects_unbounded_or_non_identifier_inputs() -> None:
    request = query(
        filters=(FieldComparison(field_id="metric-a", operator=FilterOperator.EQ, operand=0),)
    )
    validate_query_request(scope=TENANT_A, grant=grant(), request=request, control=control())
    with pytest.raises(AuthorizationDenied):
        validate_query_request(
            scope=TENANT_B,
            grant=grant(),
            request=request,
            control=control(),
        )

    with pytest.raises(ValidationError):
        AnalyticsQuery(
            dataset=DATASET_A,
            field_ids=("metric-a; DROP TABLE x",),
            page_size=1,
        )

    with pytest.raises(ContractViolation) as raised:
        validate_query_request(
            grant=grant(),
            scope=TENANT_A,
            request=query(page_size=3),
            control=control(),
        )
    assert raised.value.code is ContractViolationCode.REQUEST_LIMIT

    too_many_predicates = query(
        filters=(
            FieldComparison(field_id="metric-a", operator=FilterOperator.EQ, operand=0),
            FieldComparison(field_id="metric-b", operator=FilterOperator.GT, operand=0),
            FieldComparison(field_id="metric-b", operator=FilterOperator.LT, operand=10),
        )
    )
    with pytest.raises(ContractViolation) as predicate_error:
        validate_query_request(
            scope=TENANT_A,
            grant=grant(),
            request=too_many_predicates,
            control=control(),
        )
    assert predicate_error.value.code is ContractViolationCode.REQUEST_LIMIT


def test_aggregate_query_shape_is_engine_neutral_and_typed() -> None:
    aggregate_query = AnalyticsQuery(
        dataset=DATASET_A,
        field_ids=("region-a",),
        group_by=("region-a",),
        aggregates=(
            AggregateField(
                output_id="total-a",
                operation=AggregateOperation.SUM,
                field_id="metric-a",
            ),
        ),
        page_size=2,
    )
    validate_query_request(
        grant=grant(),
        scope=TENANT_A,
        request=aggregate_query,
        control=control(),
    )

    global_count = AnalyticsQuery(
        dataset=DATASET_A,
        aggregates=(AggregateField(output_id="row-count", operation=AggregateOperation.COUNT),),
        page_size=1,
    )
    validate_query_request(scope=TENANT_A, grant=grant(), request=global_count, control=control())

    with pytest.raises(ValidationError):
        AnalyticsQuery(
            dataset=DATASET_A,
            aggregates=(AggregateField(output_id="total-a", operation=AggregateOperation.SUM),),
            page_size=1,
        )


def test_storage_interfaces_validate_action_and_positive_limits() -> None:
    read = AnalyticsStorageRead(dataset=DATASET_A, field_ids=("metric-a",), page_size=2)
    validate_storage_read(scope=TENANT_A, grant=grant(), request=read, control=control())

    with pytest.raises(AuthorizationDenied):
        validate_storage_read(
            grant=grant(actions=frozenset({AccessAction.QUERY})),
            scope=TENANT_A,
            request=read,
            control=control(),
        )

    batch = AnalyticsStorageWrite(
        dataset=DATASET_A,
        rows=(row("row-1"),),
    )
    validate_storage_write(scope=TENANT_A, grant=grant(), request=batch, control=control())
    validate_storage_write_receipt(
        scope=TENANT_A,
        grant=grant(),
        request=batch,
        receipt=StorageWriteReceipt(dataset=DATASET_A, stored_rows=1),
    )
    with pytest.raises(ContractViolation) as raised:
        validate_storage_write(
            scope=TENANT_A,
            grant=grant(),
            request=batch,
            control=control(max_bytes=1),
        )
    assert raised.value.code is ContractViolationCode.REQUEST_LIMIT
    with pytest.raises(ContractViolation) as receipt_error:
        validate_storage_write_receipt(
            scope=TENANT_A,
            grant=grant(),
            request=batch,
            receipt=StorageWriteReceipt(dataset=DATASET_A, stored_rows=0),
        )
    assert receipt_error.value.code is ContractViolationCode.RESULT_SHAPE

    with pytest.raises(ValidationError):
        limits(deadline_seconds=0)
    with pytest.raises(ValidationError):
        limits(deadline_seconds=float("inf"))


def test_inherited_operation_ceilings_allow_exact_values() -> None:
    bounded = limits(
        deadline_seconds=10.0,
        max_rows=10_000,
        max_bytes=10 * 1024 * 1024,
        max_page_size=1_000,
    )
    assert bounded.deadline_seconds == 10.0
    assert bounded.max_rows == 10_000
    assert bounded.max_bytes == 10 * 1024 * 1024
    assert bounded.max_page_size == 1_000


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("deadline_seconds", 10.0001),
        ("max_rows", 10_001),
        ("max_bytes", 10 * 1024 * 1024 + 1),
        ("max_page_size", 1_001),
    ],
)
def test_inherited_operation_ceilings_reject_one_over(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        limits(**{field: value})


def test_query_page_accepts_exact_row_byte_boundary_and_explicit_cells() -> None:
    result = page(rows=(row("row-1"), row("row-2")))
    validate_query_page(
        scope=TENANT_A,
        grant=grant(),
        dataset=DATASET_A,
        action=AccessAction.QUERY,
        expected_columns=("metric-a", "metric-b"),
        page=result,
        control=control(max_rows=2, max_page_size=2, max_bytes=result.encoded_bytes),
    )
    empty_complete = page(rows=(), status=AnalyticsQueryStatus.COMPLETE)
    assert empty_complete.status is AnalyticsQueryStatus.COMPLETE
    assert empty_complete.rows == ()

    stale = page(
        rows=(
            row(
                "row-stale",
                first=AnalyticsCell(
                    state=AnalyticsValueState.STALE,
                    value=1,
                    observed_at=datetime(2026, 12, 6, tzinfo=timezone.utc),
                ),
            ),
        )
    )
    with pytest.raises(ContractViolation) as stale_error:
        validate_query_page(
            scope=TENANT_A,
            grant=grant(),
            dataset=DATASET_A,
            action=AccessAction.QUERY,
            expected_columns=("metric-a", "metric-b"),
            page=stale,
            control=control(),
        )
    assert stale_error.value.code is ContractViolationCode.RESULT_SHAPE


@pytest.mark.parametrize(
    ("rows", "expected_code"),
    [
        ((row("row-1"), row("row-2"), row("row-3")), ContractViolationCode.RESULT_LIMIT),
        ((row("row-1"),), ContractViolationCode.RESOURCE_MISMATCH),
        (
            (StoredAnalyticsRow(row_id="row-1", fields=(AnalyticsFieldValue(field_id="metric-a", cell=AnalyticsCell.present(0)),)),),
            ContractViolationCode.RESULT_SHAPE,
        ),
    ],
)
def test_query_page_rejects_over_limit_or_implicit_missing_cells(
    rows: tuple[StoredAnalyticsRow, ...],
    expected_code: ContractViolationCode,
) -> None:
    result = page(
        rows=rows,
        dataset=(
            DATASET_A.model_copy(update={"source_revision": 4})
            if expected_code is ContractViolationCode.RESOURCE_MISMATCH
            else DATASET_A
        ),
    )
    with pytest.raises(ContractViolation) as raised:
        validate_query_page(
            scope=TENANT_A,
            grant=grant(),
            dataset=DATASET_A,
            action=AccessAction.QUERY,
            expected_columns=("metric-a", "metric-b"),
            page=result,
            control=control(),
        )
    assert raised.value.code is expected_code


def test_query_page_rejects_one_byte_over_the_result_ceiling() -> None:
    result = page(rows=(row("row-1"),))
    with pytest.raises(ContractViolation) as raised:
        validate_query_page(
            scope=TENANT_A,
            grant=grant(),
            dataset=DATASET_A,
            action=AccessAction.QUERY,
            expected_columns=("metric-a", "metric-b"),
            page=result,
            control=control(max_bytes=result.encoded_bytes - 1),
        )
    assert raised.value.code is ContractViolationCode.RESULT_LIMIT


def test_query_page_rejects_underreported_payload_that_would_bypass_hard_cap() -> None:
    oversized_value = "x" * (10 * 1024 * 1024)
    result = page(rows=(row("row-large", first=AnalyticsCell.present(oversized_value)),))
    assert result.encoded_bytes > 10 * 1024 * 1024
    underreported = result.model_copy(update={"encoded_bytes": 1})

    with pytest.raises(ContractViolation) as raised:
        validate_query_page(
            scope=TENANT_A,
            grant=grant(),
            dataset=DATASET_A,
            action=AccessAction.QUERY,
            expected_columns=("metric-a", "metric-b"),
            page=underreported,
            control=control(max_bytes=10 * 1024 * 1024),
        )
    assert raised.value.code is ContractViolationCode.RESULT_BYTES_MISMATCH


def test_partial_unavailable_and_unsupported_results_are_explicit() -> None:
    partial = page(status=AnalyticsQueryStatus.PARTIAL, issues=(QueryIssue.UNSUPPORTED_CAPABILITY,))
    unavailable = page(status=AnalyticsQueryStatus.UNAVAILABLE, issues=(QueryIssue.SOURCE_UNAVAILABLE,))
    assert partial.status is AnalyticsQueryStatus.PARTIAL
    assert partial.issues == (QueryIssue.UNSUPPORTED_CAPABILITY,)
    assert unavailable.status is AnalyticsQueryStatus.UNAVAILABLE
    assert unavailable.issues == (QueryIssue.SOURCE_UNAVAILABLE,)

    with pytest.raises(ValidationError):
        page(status=AnalyticsQueryStatus.PARTIAL)
    with pytest.raises(ValidationError):
        page(status=AnalyticsQueryStatus.UNAVAILABLE, rows=(row("row-1"),), issues=(QueryIssue.SOURCE_UNAVAILABLE,))


def test_cancelled_operation_fails_before_returning_a_result() -> None:
    cancelled = control(cancelled=True)
    with pytest.raises(asyncio.CancelledError):
        assert_operation_active(cancelled)

