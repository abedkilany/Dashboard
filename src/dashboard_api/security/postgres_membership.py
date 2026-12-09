"""PostgreSQL current-membership lookup for already verified identities.

This adapter answers membership questions only. It does not authenticate a
subject, mint principals, provision tenants, or accept identity from a client.
Callers must pass the subject from the trusted authentication layer.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine
from uuid import UUID

from dashboard_api.security.tenant_authorization import TenantMembershipStore


class PostgresTenantMembershipStore(TenantMembershipStore):
    """Read current active membership under subject- and tenant-scoped RLS."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def is_active_member(self, *, subject: str, tenant_id: UUID) -> bool:
        if not isinstance(subject, str) or not subject.strip() or not isinstance(tenant_id, UUID):
            return False
        async with self._engine.begin() as connection:
            await connection.execute(text("SET LOCAL ROLE dashboard_app"))
            await connection.execute(
                text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                {"tenant_id": str(tenant_id)},
            )
            await connection.execute(
                text("SELECT set_config('app.subject_ref', :subject_ref, true)"),
                {"subject_ref": subject},
            )
            active = await connection.execute(
                text(
                    "SELECT active FROM dashboard_metadata.tenant_memberships "
                    "WHERE tenant_id = :tenant_id AND subject_ref = :subject_ref"
                ),
                {"tenant_id": str(tenant_id), "subject_ref": subject},
            )
            return active.scalar_one_or_none() is True
