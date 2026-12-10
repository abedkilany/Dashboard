"""Tenant-scoped PostgreSQL mapping history and decision CAS repository."""

from __future__ import annotations

import secrets
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from dashboard_api.discovery.mapping import (
    CreateReservationState,
    MappingAction,
    MappingAuditEvent,
    MappingCreateReceipt,
    MappingCreateReservation,
    MappingDecision,
    MappingMethod,
    MappingRevision,
    MappingSnapshot,
    MappingState,
)
from dashboard_api.security.tenant_authorization import TenantScope


class PostgresMappingRepository:
    """Persist immutable mapping revisions with transactional audit/CAS."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def get_latest(self, *, tenant_id: UUID, mapping_id: str) -> MappingSnapshot | None:
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id)
            rows = await self._history_rows(connection, tenant_id, mapping_id)
            if not rows:
                return None
            latest = _revision(rows[-1])
            decision_row = await self._latest_decision_row(connection, tenant_id, mapping_id, latest.revision)
        decision = _decision(decision_row) if decision_row is not None else None
        return MappingSnapshot(
            revision=latest,
            state=decision.resulting_state if decision else latest.initial_state,
            latest_decision=decision,
        )

    async def list_latest(self, *, tenant_id: UUID, limit: int) -> tuple[MappingSnapshot, ...]:
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id)
            ids = (await connection.execute(
                text("SELECT mapping_id FROM dashboard_metadata.mapping_revisions WHERE tenant_id=:tenant_id GROUP BY mapping_id ORDER BY mapping_id LIMIT :limit"),
                {"tenant_id": str(tenant_id), "limit": limit},
            )).scalars().all()
            snapshots: list[MappingSnapshot] = []
            for mapping_id in ids:
                rows = await self._history_rows(connection, tenant_id, mapping_id)
                if rows:
                    revision = _revision(rows[-1])
                    decision_row = await self._latest_decision_row(connection, tenant_id, mapping_id, revision.revision)
                    decision = _decision(decision_row) if decision_row is not None else None
                    snapshots.append(MappingSnapshot(
                        revision=revision,
                        state=decision.resulting_state if decision else revision.initial_state,
                        latest_decision=decision,
                    ))
        return tuple(snapshots)

    async def get_history(self, *, tenant_id: UUID, mapping_id: str) -> tuple[MappingRevision, ...] | None:
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id)
            rows = await self._history_rows(connection, tenant_id, mapping_id)
        return tuple(_revision(row) for row in rows) if rows else None

    async def reserve_create_request(
        self, *, tenant_id: UUID, source_id: str, request_id: str,
        request_fingerprint: str, lease_seconds: int,
    ) -> MappingCreateReservation:
        token = "mcr_" + secrets.token_hex(32)
        expiry = datetime.now(timezone.utc) + timedelta(seconds=lease_seconds)
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id)
            await connection.execute(text(
                "INSERT INTO dashboard_metadata.mapping_create_requests "
                "(tenant_id, source_id, request_id, request_fingerprint, reservation_token, lease_expires_at, state) "
                "VALUES (:tenant_id, :source_id, :request_id, :fingerprint, :token, :expiry, 'acquired') "
                "ON CONFLICT (tenant_id, source_id, request_id) DO NOTHING"
            ), {"tenant_id": str(tenant_id), "source_id": source_id, "request_id": request_id,
                "fingerprint": request_fingerprint, "token": token, "expiry": expiry})
            row = (await connection.execute(text(
                "SELECT request_fingerprint, reservation_token, lease_expires_at, state "
                "FROM dashboard_metadata.mapping_create_requests "
                "WHERE tenant_id=:tenant_id AND source_id=:source_id AND request_id=:request_id FOR UPDATE"
            ), {"tenant_id": str(tenant_id), "source_id": source_id, "request_id": request_id})).mappings().one()
            if row["request_fingerprint"] != request_fingerprint:
                return _reservation(CreateReservationState.CONFLICT, tenant_id, source_id, request_id, request_fingerprint)
            if row["state"] == "completed":
                revisions = await self._request_revisions(connection, tenant_id, source_id, request_id)
                receipt = MappingCreateReceipt(tenant_id=tenant_id, source_id=source_id,
                    request_id=request_id, request_fingerprint=request_fingerprint, revisions=revisions)
                return _reservation(CreateReservationState.COMPLETED, tenant_id, source_id, request_id, request_fingerprint, receipt=receipt)
            if row["state"] == "fenced":
                return _reservation(CreateReservationState.FENCED, tenant_id, source_id, request_id, request_fingerprint)
            if row["lease_expires_at"] > datetime.now(timezone.utc) and row["reservation_token"] != token:
                return _reservation(CreateReservationState.IN_PROGRESS, tenant_id, source_id, request_id, request_fingerprint)
            await connection.execute(text(
                "UPDATE dashboard_metadata.mapping_create_requests SET reservation_token=:token, "
                "lease_expires_at=:expiry, state='acquired' WHERE tenant_id=:tenant_id "
                "AND source_id=:source_id AND request_id=:request_id"
            ), {"token": token, "expiry": expiry, "tenant_id": str(tenant_id),
                "source_id": source_id, "request_id": request_id})
        return _reservation(CreateReservationState.ACQUIRED, tenant_id, source_id, request_id,
            request_fingerprint, token=token, expiry=expiry)

    async def release_create_reservation(self, *, reservation: MappingCreateReservation) -> None:
        if reservation.reservation_token is None:
            return
        async with self._engine.begin() as connection:
            await _tenant(connection, reservation.tenant_id)
            await connection.execute(text(
                "DELETE FROM dashboard_metadata.mapping_create_requests WHERE tenant_id=:tenant_id "
                "AND source_id=:source_id AND request_id=:request_id AND reservation_token=:token AND state='acquired'"
            ), {"tenant_id": str(reservation.tenant_id), "source_id": reservation.source_id,
                "request_id": reservation.request_id, "token": reservation.reservation_token})

    async def fence_create_reservation(self, *, reservation: MappingCreateReservation, reason_code: str) -> None:
        if reservation.reservation_token is None:
            return
        async with self._engine.begin() as connection:
            await _tenant(connection, reservation.tenant_id)
            await connection.execute(text(
                "UPDATE dashboard_metadata.mapping_create_requests SET state='fenced', reservation_token=NULL, "
                "lease_expires_at=NULL WHERE tenant_id=:tenant_id AND source_id=:source_id "
                "AND request_id=:request_id AND reservation_token=:token AND state='acquired'"
            ), {"tenant_id": str(reservation.tenant_id), "source_id": reservation.source_id,
                "request_id": reservation.request_id, "token": reservation.reservation_token})

    async def create_many_with_audit(
        self, *, revisions: tuple[MappingRevision, ...], events: tuple[MappingAuditEvent, ...],
        reservation: MappingCreateReservation,
    ) -> tuple[MappingRevision, ...] | None:
        async with self._engine.begin() as connection:
            await _tenant(connection, reservation.tenant_id)
            owner = (await connection.execute(text(
                "SELECT 1 FROM dashboard_metadata.mapping_create_requests WHERE tenant_id=:tenant_id "
                "AND source_id=:source_id AND request_id=:request_id AND request_fingerprint=:fingerprint "
                "AND reservation_token=:token AND state='acquired' AND lease_expires_at > now() FOR UPDATE"
            ), {"tenant_id": str(reservation.tenant_id), "source_id": reservation.source_id,
                "request_id": reservation.request_id, "fingerprint": reservation.request_fingerprint,
                "token": reservation.reservation_token})).scalar_one_or_none()
            if owner is None:
                return None
            for revision in revisions:
                await self._insert_revision(connection, revision, request_id=reservation.request_id)
            for event in events:
                await _audit(connection, event)
            await connection.execute(text(
                "UPDATE dashboard_metadata.mapping_create_requests SET state='completed', "
                "reservation_token=NULL, lease_expires_at=NULL WHERE tenant_id=:tenant_id "
                "AND source_id=:source_id AND request_id=:request_id"
            ), {"tenant_id": str(reservation.tenant_id), "source_id": reservation.source_id,
                "request_id": reservation.request_id})
        return revisions

    async def create_child_with_audit(
        self, *, tenant_id: UUID, mapping_id: str, expected_revision: int,
        revision: MappingRevision, events: tuple[MappingAuditEvent, ...],
    ) -> bool:
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id)
            current = (await connection.execute(text(
                "SELECT revision FROM dashboard_metadata.mapping_revisions WHERE tenant_id=:tenant_id "
                "AND mapping_id=:mapping_id ORDER BY revision DESC LIMIT 1 FOR UPDATE"
            ), {"tenant_id": str(tenant_id), "mapping_id": mapping_id})).scalar_one_or_none()
            if current != expected_revision or revision.revision != expected_revision + 1:
                return False
            for event in events:
                await _audit(connection, event)
            await self._insert_revision(connection, revision, request_id=None)
        return True

    async def decide_with_audit(
        self, *, tenant_id: UUID, mapping_id: str, expected_revision: int,
        expected_state: MappingState, expected_token: str, decision: MappingDecision,
        event: MappingAuditEvent,
    ) -> bool:
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id, decision.actor_subject)
            rows = await self._history_rows(connection, tenant_id, mapping_id)
            if not rows or rows[-1]["revision"] != expected_revision:
                return False
            latest = await self._latest_decision_row(connection, tenant_id, mapping_id, expected_revision)
            current_decision = _decision(latest) if latest is not None else None
            snapshot = MappingSnapshot(revision=_revision(rows[-1]),
                state=current_decision.resulting_state if current_decision else MappingState(rows[-1]["initial_state"]),
                latest_decision=current_decision)
            if snapshot.state is not expected_state or snapshot.decision_token != expected_token:
                return False
            action = "mapping.approve" if decision.action is MappingAction.APPROVE else "mapping.reject"
            allowed = (await connection.execute(text(
                "SELECT EXISTS (SELECT 1 FROM dashboard_metadata.subject_role_memberships m "
                "JOIN dashboard_metadata.tenant_memberships tm ON tm.tenant_id=m.tenant_id AND tm.subject_ref=m.subject_ref "
                "JOIN dashboard_metadata.source_role_grants g ON g.tenant_id=m.tenant_id AND g.role_ref=m.role_ref "
                "WHERE m.tenant_id=:tenant_id AND m.subject_ref=:subject AND tm.active AND m.active "
                "AND g.source_id=:source_id AND g.action=:action AND g.granted)"
            ), {"tenant_id": str(tenant_id), "subject": decision.actor_subject,
                "source_id": decision.source_id, "action": action})).scalar_one()
            source_current = (await connection.execute(text(
                "SELECT EXISTS (SELECT 1 FROM dashboard_metadata.source_configurations "
                "WHERE tenant_id=:tenant_id AND source_id=:source_id AND revision=:revision)"
            ), {"tenant_id": str(tenant_id), "source_id": decision.source_id,
                "revision": decision.source_revision})).scalar_one()
            if allowed is not True or source_current is not True:
                await _audit(connection, replace(
                    event, outcome="denied", action="mapping.decision.denied",
                    reason_code="action_not_authorized",
                ))
                return False
            await connection.execute(text(
                "INSERT INTO dashboard_metadata.mapping_decisions "
                "(tenant_id,mapping_id,revision,source_id,source_revision,target_id,action,resulting_state,expected_token,actor_subject,occurred_at,request_id,reason_code) "
                "VALUES (:tenant_id,:mapping_id,:revision,:source_id,:source_revision,:target_id,:action,:state,:token,:actor,:occurred,:request_id,:reason)"
            ), {"tenant_id": str(tenant_id), "mapping_id": mapping_id, "revision": expected_revision,
                "source_id": decision.source_id, "source_revision": decision.source_revision,
                "target_id": decision.target_id,
                "action": decision.action.value, "state": decision.resulting_state.value,
                "token": expected_token, "actor": decision.actor_subject, "occurred": decision.occurred_at,
                "request_id": decision.request_id, "reason": decision.reason_code})
            await _audit(connection, event)
        return True

    async def append_authorization_denial(self, *, tenant_id: UUID, event: MappingAuditEvent) -> None:
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id, event.actor_subject)
            await _audit(connection, event)

    async def approved_for_source(
        self, *, tenant_id: UUID, source_id: str, source_revision: int
    ) -> tuple[MappingRevision, ...]:
        async with self._engine.begin() as connection:
            await _tenant(connection, tenant_id)
            rows = (await connection.execute(text(
                "WITH latest AS (SELECT mapping_id, max(revision) AS revision "
                "FROM dashboard_metadata.mapping_revisions WHERE tenant_id=:tenant_id "
                "GROUP BY mapping_id) "
                "SELECT r.* FROM latest l JOIN dashboard_metadata.mapping_revisions r "
                "ON r.tenant_id=:tenant_id AND r.mapping_id=l.mapping_id AND r.revision=l.revision "
                "JOIN dashboard_metadata.mapping_decisions d ON d.tenant_id=r.tenant_id "
                "AND d.mapping_id=r.mapping_id AND d.revision=r.revision "
                "WHERE r.source_id=:source_id AND r.source_revision=:source_revision "
                "AND d.resulting_state='approved' ORDER BY r.mapping_id"
            ), {"tenant_id": str(tenant_id), "source_id": source_id,
                "source_revision": source_revision})).mappings().all()
        return tuple(_revision(row) for row in rows)

    async def _insert_revision(self, connection: AsyncConnection, revision: MappingRevision, *, request_id: str | None) -> None:
        await connection.execute(text(
            "INSERT INTO dashboard_metadata.mapping_revisions "
            "(tenant_id,mapping_id,source_id,source_revision,object_id,field_id,schema_fingerprint,target_id,"
            "method,revision,parent_revision,created_by,created_at,initial_state,provider_id,model_id,"
            "template_version,input_fingerprint,suggestion_id,request_id) "
            "VALUES (:tenant_id,:mapping_id,:source_id,:source_revision,:object_id,:field_id,:fingerprint,:target_id,"
            ":method,:revision,:parent_revision,:created_by,:created_at,:initial_state,:provider_id,:model_id,"
            ":template_version,:input_fingerprint,:suggestion_id,:request_id)"
        ), {"tenant_id": str(revision.tenant_id), "mapping_id": revision.mapping_id,
            "source_id": revision.source_id, "source_revision": revision.source_revision,
            "object_id": revision.object_id, "field_id": revision.field_id,
            "fingerprint": revision.schema_fingerprint, "target_id": revision.target_id,
            "method": revision.method.value, "revision": revision.revision,
            "parent_revision": revision.parent_revision, "created_by": revision.created_by,
            "created_at": revision.created_at, "initial_state": revision.initial_state.value,
            "provider_id": revision.provider_id, "model_id": revision.model_id,
            "template_version": revision.template_version, "input_fingerprint": revision.input_fingerprint,
            "suggestion_id": revision.suggestion_id, "request_id": request_id})

    async def _request_revisions(self, connection: AsyncConnection, tenant_id: UUID, source_id: str, request_id: str):
        rows = (await connection.execute(text(
            "SELECT * FROM dashboard_metadata.mapping_revisions WHERE tenant_id=:tenant_id "
            "AND source_id=:source_id AND request_id=:request_id ORDER BY mapping_id"
        ), {"tenant_id": str(tenant_id), "source_id": source_id, "request_id": request_id})).mappings().all()
        return tuple(_revision(row) for row in rows)

    async def _history_rows(self, connection: AsyncConnection, tenant_id: UUID, mapping_id: str):
        return (await connection.execute(text(
            "SELECT * FROM dashboard_metadata.mapping_revisions WHERE tenant_id=:tenant_id "
            "AND mapping_id=:mapping_id ORDER BY revision"
        ), {"tenant_id": str(tenant_id), "mapping_id": mapping_id})).mappings().all()

    async def _latest_decision_row(self, connection: AsyncConnection, tenant_id: UUID, mapping_id: str, revision: int):
        return (await connection.execute(text(
            "SELECT * FROM dashboard_metadata.mapping_decisions WHERE tenant_id=:tenant_id "
            "AND mapping_id=:mapping_id AND revision=:revision ORDER BY occurred_at DESC LIMIT 1"
        ), {"tenant_id": str(tenant_id), "mapping_id": mapping_id, "revision": revision})).mappings().one_or_none()


class PostgresMappingDecisionAuthorizer:
    """Current source-scoped mapping decision grants."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def is_authorized(self, *, scope: TenantScope, action: MappingAction,
        source_id: str, source_revision: int, mapping_id: str, mapping_revision: int,
        target_id: str) -> bool:
        if not isinstance(scope, TenantScope):
            return False
        try:
            async with self._engine.begin() as connection:
                await _tenant(connection, scope.tenant_id, scope.subject)
                result = await connection.execute(text(
                "SELECT EXISTS (SELECT 1 FROM dashboard_metadata.subject_role_memberships m "
                "JOIN dashboard_metadata.tenant_memberships tm ON tm.tenant_id=m.tenant_id AND tm.subject_ref=m.subject_ref "
                    "JOIN dashboard_metadata.source_role_grants g ON g.tenant_id=m.tenant_id AND g.role_ref=m.role_ref "
                    "JOIN dashboard_metadata.source_configurations s ON s.tenant_id=g.tenant_id AND s.source_id=g.source_id "
                "WHERE m.tenant_id=:tenant_id AND m.subject_ref=:subject AND tm.active AND m.active "
                    "AND g.source_id=:source_id AND g.action=:action AND g.granted AND s.revision=:source_revision)"
                ), {"tenant_id": str(scope.tenant_id), "subject": scope.subject,
                    "source_id": source_id, "source_revision": source_revision,
                    "action": action.value})
                return result.scalar_one() is True
        except Exception:
            return False


async def _tenant(connection: AsyncConnection, tenant_id: UUID, subject: str | None = None) -> None:
    await connection.execute(text("SET LOCAL ROLE dashboard_app"))
    await connection.execute(text("SELECT set_config('app.tenant_id', :tenant, true)"), {"tenant": str(tenant_id)})
    if subject is not None:
        await connection.execute(text("SELECT set_config('app.subject_ref', :subject, true)"), {"subject": subject})


async def _audit(connection: AsyncConnection, event: MappingAuditEvent) -> None:
    await connection.execute(text(
        "INSERT INTO dashboard_metadata.audit_events (event_id,tenant_id,actor_ref,action,target_ref,outcome,request_id) "
        "VALUES (:event_id,:tenant_id,:actor,:action,:target,:outcome,:request_id)"
    ), {"event_id": str(uuid4()), "tenant_id": str(event.tenant_id), "actor": event.actor_subject,
        "action": event.action[:128], "target": f"{event.mapping_id or event.source_id}:{event.revision or 0}"[:256],
        "outcome": event.outcome[:64], "request_id": UUID(event.request_id) if _is_uuid(event.request_id) else uuid4()})


def _reservation(state, tenant_id, source_id, request_id, fingerprint, *, token=None, expiry=None, receipt=None):
    return MappingCreateReservation(state=state, tenant_id=tenant_id, source_id=source_id,
        request_id=request_id, request_fingerprint=fingerprint, reservation_token=token,
        lease_expires_at=expiry, receipt=receipt)


def _revision(row) -> MappingRevision:
    return MappingRevision(mapping_id=row["mapping_id"], tenant_id=row["tenant_id"],
        source_id=row["source_id"], source_revision=row["source_revision"],
        object_id=row["object_id"], field_id=row["field_id"],
        schema_fingerprint=row["schema_fingerprint"], target_id=row["target_id"],
        method=MappingMethod(row["method"]), revision=row["revision"],
        parent_revision=row["parent_revision"], created_by=row["created_by"],
        created_at=row["created_at"], initial_state=MappingState(row["initial_state"]),
        provider_id=row["provider_id"], model_id=row["model_id"],
        template_version=row["template_version"], input_fingerprint=row["input_fingerprint"],
        suggestion_id=row["suggestion_id"])


def _decision(row) -> MappingDecision:
    return MappingDecision(mapping_id=row["mapping_id"], tenant_id=row["tenant_id"],
        source_id=row["source_id"], source_revision=row["source_revision"],
        revision=row["revision"], target_id=row["target_id"], action=MappingAction(row["action"]),
        resulting_state=MappingState(row["resulting_state"]), expected_token=row["expected_token"],
        actor_subject=row["actor_subject"], occurred_at=row["occurred_at"],
        request_id=row["request_id"], reason_code=row["reason_code"])


def _is_uuid(value: str) -> bool:
    try:
        UUID(value)
        return True
    except (TypeError, ValueError):
        return False
