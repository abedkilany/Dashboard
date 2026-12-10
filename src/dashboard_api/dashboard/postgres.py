"""PostgreSQL metadata adapter for tenant-scoped dashboard persistence."""

from __future__ import annotations

from collections.abc import Mapping
import json
from typing import Any

from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from dashboard_api.dashboard.layout import DashboardLayout, DashboardRecord
from dashboard_api.dashboard.service import (
    DashboardAuthorization,
    DashboardConflict,
    DashboardNotFound,
    DashboardService,
    DashboardUnavailable,
)
from dashboard_api.security.tenant_authorization import TenantScope

_INSERT_REVISION = text(
    "INSERT INTO dashboard_metadata.dashboard_layout_revisions "
    "(tenant_id, dashboard_id, revision, schema_version, layout) "
    "VALUES (:tenant_id, :dashboard_id, :revision, :schema_version, :layout)"
).bindparams(bindparam("layout", type_=JSONB))


class PostgresDashboardOperations:
    """Persist immutable layout revisions with tenant RLS and CAS updates.

    The supplied engine must use the dedicated runtime login, which is a member
    of ``dashboard_app`` and cannot migrate or bypass row-level security.
    Every operation sets the trusted tenant in a transaction-local setting.
    """

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def read_dashboard(
        self, *, scope: TenantScope, dashboard_id: str
    ) -> DashboardRecord:
        query = text(
            "SELECT h.current_revision AS revision, r.schema_version, r.layout "
            "FROM dashboard_metadata.dashboard_heads AS h "
            "JOIN dashboard_metadata.dashboard_layout_revisions AS r "
            "  ON r.tenant_id = h.tenant_id "
            " AND r.dashboard_id = h.dashboard_id "
            " AND r.revision = h.current_revision "
            "WHERE h.tenant_id = :tenant_id AND h.dashboard_id = :dashboard_id"
        )
        async with self._engine.begin() as connection:
            await self._set_scope(connection, scope)
            row = (
                await connection.execute(
                    query,
                    {
                        "tenant_id": scope.tenant_id,
                        "dashboard_id": dashboard_id,
                    },
                )
            ).mappings().one_or_none()
        if row is None:
            raise DashboardNotFound
        return self._record(row)

    async def create_dashboard(
        self, *, scope: TenantScope, layout: DashboardLayout
    ) -> DashboardRecord:
        try:
            async with self._engine.begin() as connection:
                await self._set_scope(connection, scope)
                await connection.execute(
                    text(
                        "INSERT INTO dashboard_metadata.dashboard_heads "
                        "(tenant_id, dashboard_id, current_revision) "
                        "VALUES (:tenant_id, :dashboard_id, 1)"
                    ),
                    {
                        "tenant_id": scope.tenant_id,
                        "dashboard_id": layout.dashboard_id,
                    },
                )
                await self._insert_revision(
                    connection, scope=scope, layout=layout, revision=1
                )
        except IntegrityError as error:
            _raise_create_integrity_error(error)
        return DashboardRecord(revision=1, layout=layout)

    async def update_dashboard(
        self,
        *,
        scope: TenantScope,
        layout: DashboardLayout,
        expected_revision: int,
    ) -> DashboardRecord:
        async with self._engine.begin() as connection:
            await self._set_scope(connection, scope)
            updated = (
                await connection.execute(
                    text(
                        "UPDATE dashboard_metadata.dashboard_heads "
                        "SET current_revision = current_revision + 1, updated_at = now() "
                        "WHERE tenant_id = :tenant_id AND dashboard_id = :dashboard_id "
                        "AND current_revision = :expected_revision "
                        "RETURNING current_revision"
                    ),
                    {
                        "tenant_id": scope.tenant_id,
                        "dashboard_id": layout.dashboard_id,
                        "expected_revision": expected_revision,
                    },
                )
            ).scalar_one_or_none()
            if updated is None:
                current = (
                    await connection.execute(
                        text(
                            "SELECT current_revision "
                            "FROM dashboard_metadata.dashboard_heads "
                            "WHERE tenant_id = :tenant_id AND dashboard_id = :dashboard_id"
                        ),
                        {
                            "tenant_id": scope.tenant_id,
                            "dashboard_id": layout.dashboard_id,
                        },
                    )
                ).scalar_one_or_none()
                if current is None:
                    raise DashboardNotFound
                raise DashboardConflict
            await self._insert_revision(
                connection, scope=scope, layout=layout, revision=updated
            )
        return DashboardRecord(revision=updated, layout=layout)

    @staticmethod
    async def _set_scope(connection: AsyncConnection, scope: TenantScope) -> None:
        if not isinstance(scope, TenantScope):
            raise DashboardUnavailable
        await connection.execute(text("SET LOCAL ROLE dashboard_app"))
        await connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(scope.tenant_id)},
        )

    @staticmethod
    async def _insert_revision(
        connection: AsyncConnection,
        *,
        scope: TenantScope,
        layout: DashboardLayout,
        revision: int,
    ) -> None:
        await connection.execute(
            _INSERT_REVISION,
            {
                "tenant_id": scope.tenant_id,
                "dashboard_id": layout.dashboard_id,
                "revision": revision,
                "schema_version": layout.schema_version,
                "layout": layout.model_dump(mode="json"),
            },
        )

    @staticmethod
    def _record(row: Mapping[str, Any]) -> DashboardRecord:
        try:
            # JSONB drivers decode arrays as Python lists. Pydantic's strict
            # JSON parser accepts wire arrays for tuple fields while retaining
            # strict scalar handling for the serialized contract.
            payload = json.dumps(row["layout"], separators=(",", ":"))
            layout = DashboardLayout.model_validate_json(payload)
            if layout.schema_version != row["schema_version"]:
                raise ValueError("layout schema version mismatch")
            return DashboardRecord(revision=row["revision"], layout=layout)
        except Exception:
            raise DashboardUnavailable from None


def _is_dashboard_head_duplicate(error: IntegrityError) -> bool:
    """Identify only the create conflict's named PostgreSQL constraint."""
    driver_error = error.orig
    sqlstate = getattr(driver_error, "sqlstate", None) or getattr(
        driver_error, "pgcode", None
    )
    diagnostic = getattr(driver_error, "diag", None)
    constraint_name = getattr(diagnostic, "constraint_name", None)
    return sqlstate == "23505" and constraint_name == "pk_dashboard_heads"


def _raise_create_integrity_error(error: IntegrityError) -> None:
    if _is_dashboard_head_duplicate(error):
        raise DashboardConflict from None
    raise DashboardUnavailable from None


def create_postgres_dashboard_service(
    *,
    database_url: str,
    authorization: DashboardAuthorization,
) -> tuple[DashboardService, AsyncEngine]:
    """Compose the PostgreSQL adapter with the dashboard service.

    The returned engine must be disposed by the application lifespan. The URL
    must use SQLAlchemy's async psycopg driver and the dedicated runtime login.
    """
    url = make_url(database_url)
    if url.drivername != "postgresql+psycopg":
        raise ValueError("dashboard metadata requires a postgresql+psycopg async URL")
    engine = create_async_engine(url, pool_pre_ping=True)
    service = DashboardService(
        authorization=authorization,
        operations=PostgresDashboardOperations(engine),
    )
    return service, engine
