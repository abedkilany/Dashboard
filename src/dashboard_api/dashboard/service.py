"""Tenant-scoped dashboard persistence orchestration."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel

from dashboard_api.dashboard.layout import DashboardLayout, DashboardRecord
from dashboard_api.security.tenant_authorization import TenantScope


class DashboardAction(StrEnum):
    READ = "read"
    DEFINE = "define"


class DashboardAuthorization(Protocol):
    """Current server-side policy; absent or failing policy denies access."""

    async def is_allowed(
        self,
        *,
        scope: TenantScope,
        resource_type: str,
        resource_id: str,
        action: DashboardAction,
    ) -> bool: ...


class DashboardOperations(Protocol):
    """Tenant-scoped metadata port; adapters enforce tenant isolation."""

    async def read_dashboard(
        self, *, scope: TenantScope, dashboard_id: str
    ) -> DashboardRecord: ...

    async def create_dashboard(
        self, *, scope: TenantScope, layout: DashboardLayout
    ) -> DashboardRecord: ...

    async def update_dashboard(
        self,
        *,
        scope: TenantScope,
        layout: DashboardLayout,
        expected_revision: int,
    ) -> DashboardRecord: ...


class DashboardDenied(Exception):
    """Safe authorization failure without policy details."""


class DashboardUnavailable(Exception):
    """Safe persistence or composition failure without backend prose."""


class DashboardNotFound(Exception):
    """Dashboard does not exist or is intentionally concealed."""


class DashboardConflict(Exception):
    """Create collision or stale expected revision."""


def _revalidate(value: object, model_type: type[BaseModel]) -> BaseModel:
    if not isinstance(value, model_type):
        raise DashboardUnavailable
    try:
        return model_type.model_validate(value.model_dump(mode="python"))
    except Exception:
        raise DashboardUnavailable from None


class DashboardService:
    """Authorize first, then persist through an atomic tenant-scoped port."""

    def __init__(
        self,
        *,
        authorization: DashboardAuthorization,
        operations: DashboardOperations,
    ) -> None:
        self._authorization = authorization
        self._operations = operations

    async def read(self, *, scope: TenantScope, dashboard_id: str) -> DashboardRecord:
        await self._authorize(scope, dashboard_id, DashboardAction.READ)
        result = _revalidate(
            await self._invoke(
                self._operations.read_dashboard,
                scope=scope,
                dashboard_id=dashboard_id,
            ),
            DashboardRecord,
        )
        assert isinstance(result, DashboardRecord)
        if result.layout.dashboard_id != dashboard_id:
            raise DashboardUnavailable
        return result

    async def save(
        self,
        *,
        scope: TenantScope,
        layout: DashboardLayout,
        expected_revision: int | None,
    ) -> DashboardRecord:
        if expected_revision is not None and (
            type(expected_revision) is not int or expected_revision < 1
        ):
            raise DashboardUnavailable
        validated_layout = _revalidate(layout, DashboardLayout)
        assert isinstance(validated_layout, DashboardLayout)
        await self._authorize(
            scope, validated_layout.dashboard_id, DashboardAction.DEFINE
        )
        if expected_revision is None:
            value = await self._invoke(
                self._operations.create_dashboard,
                scope=scope,
                layout=validated_layout,
            )
            expected_result_revision = 1
        else:
            value = await self._invoke(
                self._operations.update_dashboard,
                scope=scope,
                layout=validated_layout,
                expected_revision=expected_revision,
            )
            expected_result_revision = expected_revision + 1
        result = _revalidate(value, DashboardRecord)
        assert isinstance(result, DashboardRecord)
        if (
            result.layout.dashboard_id != validated_layout.dashboard_id
            or result.layout != validated_layout
            or result.revision != expected_result_revision
        ):
            raise DashboardUnavailable
        return result

    async def _authorize(
        self, scope: TenantScope, dashboard_id: str, action: DashboardAction
    ) -> None:
        if not isinstance(scope, TenantScope):
            raise DashboardDenied
        try:
            allowed = await self._authorization.is_allowed(
                scope=scope,
                resource_type="dashboard",
                resource_id=dashboard_id,
                action=action,
            )
        except Exception:
            raise DashboardDenied from None
        if allowed is not True:
            raise DashboardDenied

    @staticmethod
    async def _invoke(operation, **kwargs):
        try:
            return await operation(**kwargs)
        except (DashboardDenied, DashboardNotFound, DashboardConflict):
            raise
        except Exception:
            raise DashboardUnavailable from None
