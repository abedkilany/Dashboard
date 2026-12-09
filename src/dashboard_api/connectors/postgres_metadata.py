"""Tenant-qualified PostgreSQL source metadata and grant adapters."""

from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from dashboard_api.connectors.contract import SourceIdentity
from dashboard_api.connectors.source_lifecycle import (
    SourceAction,
    SourceAuditEvent,
    SourceConfiguration,
)
from dashboard_api.security.tenant_authorization import (
    CredentialAction,
    CredentialReferenceAuthorizer,
    TenantScope,
)


class PostgresSourceConfigurationRepository:
    """Persist source configuration and its audit event atomically."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def get(self, *, tenant_id: UUID, source_id: str) -> SourceConfiguration | None:
        async with self._engine.begin() as connection:
            await self._set_context(connection, tenant_id=tenant_id)
            result = await connection.execute(
                text(
                    "SELECT tenant_id, source_id, display_name, engine, secret_ref, read_only, revision "
                    "FROM dashboard_metadata.source_configurations "
                    "WHERE tenant_id = :tenant_id AND source_id = :source_id"
                ),
                {"tenant_id": str(tenant_id), "source_id": source_id},
            )
            row = result.mappings().one_or_none()
        return _configuration(row) if row is not None else None

    async def list(self, *, tenant_id: UUID) -> tuple[SourceConfiguration, ...]:
        async with self._engine.begin() as connection:
            await self._set_context(connection, tenant_id=tenant_id)
            result = await connection.execute(
                text(
                    "SELECT tenant_id, source_id, display_name, engine, secret_ref, read_only, revision "
                    "FROM dashboard_metadata.source_configurations "
                    "WHERE tenant_id = :tenant_id ORDER BY source_id"
                ),
                {"tenant_id": str(tenant_id)},
            )
            rows = result.mappings().all()
        return tuple(_configuration(row) for row in rows)

    async def create_with_audit(
        self,
        *,
        configuration: SourceConfiguration,
        event: SourceAuditEvent,
    ) -> bool:
        async with self._engine.begin() as connection:
            await self._set_context(
                connection,
                tenant_id=configuration.tenant_id,
                subject=event.actor_subject,
            )
            if not await _bind_allowed(
                connection,
                tenant_id=configuration.tenant_id,
                subject=event.actor_subject,
                source_id=configuration.identity.source_id,
            ):
                return False
            inserted = await connection.execute(
                text(
                    "INSERT INTO dashboard_metadata.source_configurations "
                    "(tenant_id, source_id, display_name, engine, secret_ref, read_only, revision) "
                    "VALUES (:tenant_id, :source_id, :display_name, :engine, :secret_ref, true, 1) "
                    "ON CONFLICT (tenant_id, source_id) DO NOTHING RETURNING source_id"
                ),
                _configuration_params(configuration),
            )
            if inserted.scalar_one_or_none() is None:
                return False
            await _audit(connection, event)
            return True

    async def mutate_with_audit(
        self,
        *,
        tenant_id: UUID,
        source_id: str,
        expected_revision: int,
        replacement: SourceConfiguration | None,
        event: SourceAuditEvent,
    ) -> bool:
        async with self._engine.begin() as connection:
            await self._set_context(
                connection, tenant_id=tenant_id, subject=event.actor_subject
            )
            if not await _bind_allowed(
                connection,
                tenant_id=tenant_id,
                subject=event.actor_subject,
                source_id=source_id,
            ):
                return False
            if replacement is None:
                changed = await connection.execute(
                    text(
                        "DELETE FROM dashboard_metadata.source_configurations "
                        "WHERE tenant_id = :tenant_id AND source_id = :source_id "
                        "AND revision = :expected_revision"
                    ),
                    {
                        "tenant_id": str(tenant_id),
                        "source_id": source_id,
                        "expected_revision": expected_revision,
                    },
                )
                if changed.rowcount != 1:
                    return False
                await connection.execute(
                    text(
                        "DELETE FROM dashboard_metadata.source_role_grants "
                        "WHERE tenant_id = :tenant_id AND source_id = :source_id"
                    ),
                    {"tenant_id": str(tenant_id), "source_id": source_id},
                )
            else:
                params = _configuration_params(replacement)
                params["expected_revision"] = expected_revision
                changed = await connection.execute(
                    text(
                        "UPDATE dashboard_metadata.source_configurations SET "
                        "display_name = :display_name, engine = :engine, secret_ref = :secret_ref, "
                        "read_only = true, revision = :revision, updated_at = now() "
                        "WHERE tenant_id = :tenant_id AND source_id = :source_id "
                        "AND revision = :expected_revision"
                    ),
                    params,
                )
                if changed.rowcount != 1:
                    return False
            await _audit(connection, event)
            return True

    @staticmethod
    async def _set_context(connection, *, tenant_id: UUID, subject: str | None = None) -> None:
        await connection.execute(text("SET LOCAL ROLE dashboard_app"))
        await connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant, true)"),
            {"tenant": str(tenant_id)},
        )
        if subject is not None:
            await connection.execute(
                text("SELECT set_config('app.subject_ref', :subject, true)"),
                {"subject": subject},
            )


class PostgresCredentialReferenceAuthorizer(CredentialReferenceAuthorizer):
    """Check current subject role, source grant, and reference binding."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def is_authorized(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        secret_ref: str,
        action: CredentialAction,
    ) -> bool:
        if not isinstance(scope, TenantScope) or not isinstance(action, CredentialAction):
            return False
        if not scope.subject or not source_id or not secret_ref:
            return False
        try:
            async with self._engine.begin() as connection:
                await PostgresSourceConfigurationRepository._set_context(
                    connection, tenant_id=scope.tenant_id, subject=scope.subject
                )
                if action is CredentialAction.BIND:
                    result = await connection.execute(
                        text(
                            "SELECT EXISTS (SELECT 1 FROM dashboard_metadata.subject_role_memberships m "
                            "JOIN dashboard_metadata.tenant_memberships tm ON tm.tenant_id=m.tenant_id AND tm.subject_ref=m.subject_ref "
                            "JOIN dashboard_metadata.source_role_grants g "
                            "ON g.tenant_id = m.tenant_id AND g.role_ref = m.role_ref "
                            "WHERE m.tenant_id = :tenant_id AND m.subject_ref = :subject "
                            "AND tm.active AND m.active AND g.source_id = :source_id "
                            "AND g.action = 'bind' AND g.granted)"
                        ),
                        {
                            "tenant_id": str(scope.tenant_id),
                            "subject": scope.subject,
                            "source_id": source_id,
                        },
                    )
                else:
                    result = await connection.execute(
                        text(
                            "SELECT EXISTS (SELECT 1 FROM dashboard_metadata.subject_role_memberships m "
                            "JOIN dashboard_metadata.tenant_memberships tm ON tm.tenant_id=m.tenant_id AND tm.subject_ref=m.subject_ref "
                            "JOIN dashboard_metadata.source_role_grants g "
                            "ON g.tenant_id = m.tenant_id AND g.role_ref = m.role_ref "
                            "JOIN dashboard_metadata.source_configurations s "
                            "ON s.tenant_id = g.tenant_id AND s.source_id = g.source_id "
                            "WHERE m.tenant_id = :tenant_id AND m.subject_ref = :subject "
                            "AND tm.active AND m.active AND g.source_id = :source_id "
                            "AND g.action = 'resolve' AND g.granted "
                            "AND s.secret_ref = :secret_ref AND s.read_only)"
                        ),
                        {
                            "tenant_id": str(scope.tenant_id),
                            "subject": scope.subject,
                            "source_id": source_id,
                            "secret_ref": secret_ref,
                        },
                    )
                allowed = result.scalar_one() is True
                if not allowed:
                    await connection.execute(
                        text(
                            "INSERT INTO dashboard_metadata.audit_events "
                            "(event_id,tenant_id,actor_ref,action,target_ref,outcome,request_id) "
                            "VALUES (:event_id,:tenant_id,:actor,:action,:target,'denied',:request_id)"
                        ),
                        {
                            "event_id": str(uuid4()),
                            "tenant_id": str(scope.tenant_id),
                            "actor": scope.subject,
                            "action": f"authorization.denied.source.{action.value}",
                            "target": source_id,
                            "request_id": str(uuid4()),
                        },
                    )
                return allowed
        except Exception:
            return False


async def _audit(connection, event: SourceAuditEvent) -> None:
    await connection.execute(
        text(
            "INSERT INTO dashboard_metadata.audit_events "
            "(event_id, tenant_id, actor_ref, action, target_ref, outcome, request_id) "
            "VALUES (:event_id, :tenant_id, :actor, :action, :target, 'success', :request_id)"
        ),
        {
            "event_id": str(uuid4()),
            "tenant_id": str(event.tenant_id),
            "actor": event.actor_subject,
            "action": f"source.{event.action.value}",
            "target": f"{event.source_id}@{event.revision}",
            "request_id": str(uuid4()),
        },
    )


async def _bind_allowed(connection, *, tenant_id: UUID, subject: str, source_id: str) -> bool:
    result = await connection.execute(
        text(
            "SELECT EXISTS (SELECT 1 FROM dashboard_metadata.tenant_memberships tm "
            "JOIN dashboard_metadata.subject_role_memberships m "
            "ON m.tenant_id=tm.tenant_id AND m.subject_ref=tm.subject_ref "
            "JOIN dashboard_metadata.source_role_grants g "
            "ON g.tenant_id=m.tenant_id AND g.role_ref=m.role_ref "
            "WHERE tm.tenant_id=:tenant_id AND tm.subject_ref=:subject AND tm.active "
            "AND m.active AND g.source_id=:source_id AND g.action='bind' AND g.granted)"
        ),
        {"tenant_id": str(tenant_id), "subject": subject, "source_id": source_id},
    )
    return result.scalar_one() is True


def _configuration(row) -> SourceConfiguration:
    identity = SourceIdentity.model_validate(
        {
            "source_id": row["source_id"],
            "engine": row["engine"],
            "secret_ref": row["secret_ref"],
            "read_only": row["read_only"],
        },
        strict=True,
    )
    return SourceConfiguration(
        tenant_id=row["tenant_id"],
        identity=identity,
        revision=row["revision"],
        display_name=row["display_name"],
    )


def _configuration_params(configuration: SourceConfiguration) -> dict[str, str | int]:
    return {
        "tenant_id": str(configuration.tenant_id),
        "source_id": configuration.identity.source_id,
        "display_name": configuration.display_name or configuration.identity.source_id,
        "engine": configuration.identity.engine,
        "secret_ref": configuration.identity.secret_ref,
        "revision": configuration.revision,
    }
