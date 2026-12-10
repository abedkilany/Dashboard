"""Current PostgreSQL-backed role, resource, and analytics authorization."""

from __future__ import annotations

import hashlib
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AnalyticsAuthorizationPort,
    AnalyticsDataset,
    AnalyticsOperationControl,
    AuthorizationDenied as AnalyticsAuthorizationDenied,
)
from dashboard_api.analytics.semantic_api import SemanticAction
from dashboard_api.dashboard.service import DashboardAction
from dashboard_api.security.tenant_authorization import TenantScope


class PostgresResourceAuthorization:
    """Authorize current semantic/dashboard resource actions from role grants."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def is_allowed(
        self,
        *,
        scope: TenantScope,
        resource_type: str,
        resource_id: str,
        action: SemanticAction | DashboardAction | str,
    ) -> bool:
        if (
            not isinstance(scope, TenantScope)
            or not scope.subject
            or resource_type not in {"semantic_model", "kpi", "dashboard"}
            or not resource_id
            or len(resource_id) > 128
        ):
            return False
        action_value = getattr(action, "value", action)
        if action_value not in {"read", "define", "execute"}:
            return False
        try:
            async with self._engine.begin() as connection:
                await _set_scope(connection, scope)
                result = await connection.execute(
                    text(
                        "SELECT EXISTS (SELECT 1 "
                        "FROM dashboard_metadata.subject_role_memberships m "
                        "JOIN dashboard_metadata.tenant_memberships tm ON tm.tenant_id=m.tenant_id AND tm.subject_ref=m.subject_ref "
                        "JOIN dashboard_metadata.resource_role_grants g "
                        "ON g.tenant_id = m.tenant_id AND g.role_ref = m.role_ref "
                        "WHERE m.tenant_id = :tenant_id AND m.subject_ref = :subject "
                        "AND tm.active AND m.active AND g.resource_type = :resource_type "
                        "AND g.resource_id = :resource_id AND g.action = :action "
                        "AND g.granted)"
                    ),
                    {
                        "tenant_id": str(scope.tenant_id),
                        "subject": scope.subject,
                        "resource_type": resource_type,
                        "resource_id": resource_id,
                        "action": action_value,
                    },
                )
                allowed = result.scalar_one() is True
                if not allowed:
                    await _denied_audit(
                        connection,
                        tenant_id=scope.tenant_id,
                        subject=scope.subject,
                        action=f"authorization.denied.{action_value}",
                        target=f"{resource_type}:{resource_id}",
                    )
                return allowed
        except Exception:
            return False


class PostgresAnalyticsAuthorization(AnalyticsAuthorizationPort):
    """Mint dataset/action grants only from current subject roles and source rev."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def authorize(
        self,
        *,
        scope: TenantScope,
        dataset: AnalyticsDataset,
        action: AccessAction,
        control: AnalyticsOperationControl,
    ) -> AccessGrant:
        if (
            not isinstance(scope, TenantScope)
            or not scope.subject
            or type(dataset) is not AnalyticsDataset
            or type(action) is not AccessAction
            or control.cancellation.is_set()
        ):
            raise AnalyticsAuthorizationDenied("analytics access denied")
        try:
            async with self._engine.begin() as connection:
                await _set_scope(connection, scope)
                result = await connection.execute(
                    text(
                        "SELECT g.grant_id::text AS grant_id, g.revision "
                        "FROM dashboard_metadata.subject_role_memberships m "
                        "JOIN dashboard_metadata.tenant_memberships tm ON tm.tenant_id=m.tenant_id AND tm.subject_ref=m.subject_ref "
                        "JOIN dashboard_metadata.dataset_role_grants g "
                        "ON g.tenant_id = m.tenant_id AND g.role_ref = m.role_ref "
                        "JOIN dashboard_metadata.source_configurations s "
                        "ON s.tenant_id = g.tenant_id AND s.source_id = g.source_id "
                        "WHERE m.tenant_id = :tenant_id AND m.subject_ref = :subject "
                        "AND tm.active AND m.active AND g.source_id = :source_id AND g.dataset_id = :dataset_id "
                        "AND g.action = :action AND g.granted "
                        "AND s.revision = :source_revision AND s.read_only"
                    ),
                    {
                        "tenant_id": str(scope.tenant_id),
                        "subject": scope.subject,
                        "source_id": dataset.source_id,
                        "dataset_id": dataset.dataset_id,
                        "action": action.value,
                        "source_revision": dataset.source_revision,
                    },
                )
                rows = result.mappings().all()
                if not rows:
                    await _denied_audit(
                        connection,
                        tenant_id=scope.tenant_id,
                        subject=scope.subject,
                        action=f"authorization.denied.analytics.{action.value}",
                        target=f"{dataset.source_id}:{dataset.dataset_id}",
                    )
            if not rows:
                raise AnalyticsAuthorizationDenied("analytics access denied")
            # Binding the grant identity to every matching active role means
            # revoking one of several roles invalidates prior cursors/grants.
            grant_ids = sorted(str(row["grant_id"]) for row in rows)
            grant_id = hashlib.sha256("|".join(grant_ids).encode("ascii")).hexdigest()[:32]
            revision = max(int(row["revision"]) for row in rows)
            return AccessGrant(
                scope=scope,
                dataset=dataset,
                actions=frozenset({action}),
                grant_id=grant_id,
                authorization_revision=revision,
            )
        except AnalyticsAuthorizationDenied:
            raise
        except Exception:
            raise AnalyticsAuthorizationDenied("analytics access denied") from None


async def _set_scope(connection, scope: TenantScope) -> None:
    await connection.execute(text("SET LOCAL ROLE dashboard_app"))
    await connection.execute(
        text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
        {"tenant_id": str(scope.tenant_id)},
    )
    await connection.execute(
        text("SELECT set_config('app.subject_ref', :subject, true)"),
        {"subject": scope.subject},
    )


async def _denied_audit(connection, *, tenant_id, subject: str, action: str, target: str) -> None:
    await connection.execute(
        text(
            "INSERT INTO dashboard_metadata.audit_events "
            "(event_id,tenant_id,actor_ref,action,target_ref,outcome,request_id) "
            "VALUES (:event_id,:tenant_id,:actor,:action,:target,'denied',:request_id)"
        ),
        {
            "event_id": str(uuid4()),
            "tenant_id": str(tenant_id),
            "actor": subject,
            "action": action[:128],
            "target": target[:256],
            "request_id": str(uuid4()),
        },
    )
