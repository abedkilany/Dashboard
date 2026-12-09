"""Durable tenant-qualified semantic and KPI definition revisions."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Mapping
from typing import Any
from uuid import uuid4

from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from dashboard_api.analytics.kpi import KpiDefinition
from dashboard_api.analytics.semantic import SemanticModel
from dashboard_api.analytics.semantic_api import (
    SemanticApiConflict,
    SemanticApiNotFound,
    SemanticApiUnavailable,
)
from dashboard_api.analytics.semantic_result import SemanticResult
from dashboard_api.security.tenant_authorization import TenantScope

_INSERT_MODEL = text(
    "INSERT INTO dashboard_metadata.semantic_model_revisions "
    "(tenant_id, model_id, revision, definition) "
    "VALUES (:tenant_id, :model_id, :revision, :definition)"
).bindparams(bindparam("definition", type_=JSONB))
_INSERT_KPI = text(
    "INSERT INTO dashboard_metadata.kpi_definitions "
    "(tenant_id, kpi_id, version, definition) "
    "VALUES (:tenant_id, :kpi_id, :version, :definition) "
    "ON CONFLICT (tenant_id, kpi_id, version) DO NOTHING RETURNING version"
).bindparams(bindparam("definition", type_=JSONB))


class PostgresSemanticOperations:
    """Persist definitions; execute only through an injected real query port."""

    def __init__(
        self,
        engine: AsyncEngine,
        *,
        query_executor: Callable[..., Awaitable[SemanticResult]] | None = None,
    ) -> None:
        self._engine = engine
        self._query_executor = query_executor

    def set_query_executor(
        self, query_executor: Callable[..., Awaitable[SemanticResult]]
    ) -> None:
        """Install the composed executor after its analytics services exist."""
        if not callable(query_executor):
            raise TypeError("semantic query executor must be callable")
        self._query_executor = query_executor

    async def read_model(self, *, scope: TenantScope, model_id: str) -> SemanticModel:
        async with self._engine.begin() as connection:
            await self._scope(connection, scope)
            row = (
                await connection.execute(
                    text(
                        "SELECT r.definition FROM dashboard_metadata.semantic_model_heads h "
                        "JOIN dashboard_metadata.semantic_model_revisions r "
                        "ON r.tenant_id = h.tenant_id AND r.model_id = h.model_id "
                        "AND r.revision = h.current_revision "
                        "WHERE h.tenant_id = :tenant_id AND h.model_id = :model_id"
                    ),
                    {"tenant_id": str(scope.tenant_id), "model_id": model_id},
                )
            ).mappings().one_or_none()
        if row is None:
            raise SemanticApiNotFound
        return _model(row["definition"], SemanticModel)

    async def define_model(self, *, scope: TenantScope, model: SemanticModel) -> SemanticModel:
        async with self._engine.begin() as connection:
            await self._scope(connection, scope)
            current = (
                await connection.execute(
                    text(
                        "SELECT current_revision FROM dashboard_metadata.semantic_model_heads "
                        "WHERE tenant_id = :tenant_id AND model_id = :model_id FOR UPDATE"
                    ),
                    {"tenant_id": str(scope.tenant_id), "model_id": model.model_id},
                )
            ).scalar_one_or_none()
            if current is None:
                if model.revision != 1:
                    raise SemanticApiConflict
                await connection.execute(
                    text(
                        "INSERT INTO dashboard_metadata.semantic_model_heads "
                        "(tenant_id, model_id, current_revision) VALUES (:tenant_id, :model_id, 1)"
                    ),
                    {"tenant_id": str(scope.tenant_id), "model_id": model.model_id},
                )
            else:
                if model.revision != current + 1:
                    raise SemanticApiConflict
                await connection.execute(
                    text(
                        "UPDATE dashboard_metadata.semantic_model_heads "
                        "SET current_revision = :revision, updated_at = now() "
                        "WHERE tenant_id = :tenant_id AND model_id = :model_id"
                    ),
                    {
                        "tenant_id": str(scope.tenant_id),
                        "model_id": model.model_id,
                        "revision": model.revision,
                    },
                )
            await connection.execute(
                _INSERT_MODEL,
                {
                    "tenant_id": str(scope.tenant_id),
                    "model_id": model.model_id,
                    "revision": model.revision,
                    "definition": model.model_dump(mode="json"),
                },
            )
            await _audit(
                connection,
                scope=scope,
                action="semantic.model_defined",
                target=f"{model.model_id}@{model.revision}",
            )
        return model

    async def read_kpi(
        self, *, scope: TenantScope, kpi_id: str, version: int
    ) -> KpiDefinition:
        async with self._engine.begin() as connection:
            await self._scope(connection, scope)
            row = (
                await connection.execute(
                    text(
                        "SELECT definition FROM dashboard_metadata.kpi_definitions "
                        "WHERE tenant_id = :tenant_id AND kpi_id = :kpi_id AND version = :version"
                    ),
                    {
                        "tenant_id": str(scope.tenant_id),
                        "kpi_id": kpi_id,
                        "version": version,
                    },
                )
            ).mappings().one_or_none()
        if row is None:
            raise SemanticApiNotFound
        return _model(row["definition"], KpiDefinition)

    async def define_kpi(
        self, *, scope: TenantScope, definition: KpiDefinition
    ) -> KpiDefinition:
        async with self._engine.begin() as connection:
            await self._scope(connection, scope)
            inserted = await connection.execute(
                _INSERT_KPI,
                {
                    "tenant_id": str(scope.tenant_id),
                    "kpi_id": definition.kpi_id,
                    "version": definition.version,
                    "definition": definition.model_dump(mode="json"),
                },
            )
            if inserted.scalar_one_or_none() is None:
                raise SemanticApiConflict
            await _audit(
                connection,
                scope=scope,
                action="semantic.kpi_defined",
                target=f"{definition.kpi_id}@{definition.version}",
            )
        return definition

    async def execute_kpi(
        self, *, scope: TenantScope, kpi_id: str, version: int
    ) -> SemanticResult:
        if self._query_executor is None:
            raise SemanticApiUnavailable
        definition = await self.read_kpi(scope=scope, kpi_id=kpi_id, version=version)
        try:
            result = await self._query_executor(scope=scope, definition=definition)
            if type(result) is not SemanticResult:
                raise ValueError
            return SemanticResult.model_validate(result.model_dump(mode="python"), strict=True)
        except Exception:
            raise SemanticApiUnavailable from None

    @staticmethod
    async def _scope(connection: AsyncConnection, scope: TenantScope) -> None:
        if not isinstance(scope, TenantScope):
            raise SemanticApiUnavailable
        await connection.execute(text("SET LOCAL ROLE dashboard_app"))
        await connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(scope.tenant_id)},
        )


async def _audit(
    connection: AsyncConnection,
    *,
    scope: TenantScope,
    action: str,
    target: str,
) -> None:
    await connection.execute(
        text(
            "INSERT INTO dashboard_metadata.audit_events "
            "(event_id, tenant_id, actor_ref, action, target_ref, outcome, request_id) "
            "VALUES (:event_id, :tenant_id, :actor, :action, :target, 'success', :request_id)"
        ),
        {
            "event_id": str(uuid4()),
            "tenant_id": str(scope.tenant_id),
            "actor": scope.subject,
            "action": action,
            "target": target,
            "request_id": str(uuid4()),
        },
    )


def _model(value: Any, model_type):
    try:
        payload = json.dumps(value, separators=(",", ":"))
        return model_type.model_validate_json(payload)
    except Exception:
        raise SemanticApiUnavailable from None
