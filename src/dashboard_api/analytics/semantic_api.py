"""Versioned, engine-neutral semantic API orchestration.

The HTTP layer accepts only a server-resolved :class:`TenantScope`. It asks a
current server-side policy port for each resource/action pair before calling a
separate operation port. KPI owner fields remain attribution metadata and are
never used to authorize an operation.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from enum import StrEnum
from typing import Protocol, TypeVar

from dashboard_api.analytics.kpi import KpiDefinition
from dashboard_api.analytics.semantic import SemanticModel
from dashboard_api.analytics.semantic_result import SemanticResult
from dashboard_api.security.tenant_authorization import TenantScope

_Result = TypeVar("_Result")


class SemanticAction(StrEnum):
    READ = "read"
    DEFINE = "define"
    EXECUTE = "execute"


class SemanticApiAuthorization(Protocol):
    """Current server-side resource policy; missing policy denies access."""

    async def is_allowed(
        self,
        *,
        scope: TenantScope,
        resource_type: str,
        resource_id: str,
        action: SemanticAction,
    ) -> bool: ...


class SemanticApiOperations(Protocol):
    """Persistence/execution ports; adapters must remain tenant scoped."""

    async def read_model(self, *, scope: TenantScope, model_id: str) -> SemanticModel: ...

    async def define_model(
        self, *, scope: TenantScope, model: SemanticModel
    ) -> SemanticModel: ...

    async def read_kpi(
        self, *, scope: TenantScope, kpi_id: str, version: int
    ) -> KpiDefinition: ...

    async def define_kpi(
        self, *, scope: TenantScope, definition: KpiDefinition
    ) -> KpiDefinition: ...

    async def execute_kpi(
        self, *, scope: TenantScope, kpi_id: str, version: int
    ) -> SemanticResult: ...


class SemanticApiDenied(Exception):
    """Safe authorization denial without resource or policy diagnostics."""


class SemanticApiUnavailable(Exception):
    """Safe unavailable-operation failure without backend prose."""


class SemanticApiNotFound(Exception):
    """Safe resource-not-found signal from the operation port."""


class SemanticApiConflict(Exception):
    """Safe immutable-version or concurrent-definition conflict signal."""


class SemanticApiService:
    """Authorize every operation before touching its tenant-scoped port."""

    def __init__(
        self,
        *,
        authorization: SemanticApiAuthorization,
        operations: SemanticApiOperations,
    ) -> None:
        self._authorization = authorization
        self._operations = operations

    async def read_model(self, *, scope: TenantScope, model_id: str) -> SemanticModel:
        await self._authorize(scope, "semantic_model", model_id, SemanticAction.READ)
        return await self._invoke(self._operations.read_model, scope=scope, model_id=model_id)

    async def define_model(self, *, scope: TenantScope, model: SemanticModel) -> SemanticModel:
        await self._authorize(scope, "semantic_model", model.model_id, SemanticAction.DEFINE)
        return await self._invoke(self._operations.define_model, scope=scope, model=model)

    async def read_kpi(self, *, scope: TenantScope, kpi_id: str, version: int) -> KpiDefinition:
        await self._authorize(scope, "kpi", kpi_id, SemanticAction.READ)
        return await self._invoke(
            self._operations.read_kpi, scope=scope, kpi_id=kpi_id, version=version
        )

    async def define_kpi(
        self, *, scope: TenantScope, definition: KpiDefinition
    ) -> KpiDefinition:
        await self._authorize(scope, "kpi", definition.kpi_id, SemanticAction.DEFINE)
        if definition.owner.kind.value == "tenant" and definition.owner.owner_id != str(scope.tenant_id):
            raise SemanticApiDenied
        if definition.owner.kind.value == "user" and definition.owner.owner_id != scope.subject:
            raise SemanticApiDenied
        return await self._invoke(self._operations.define_kpi, scope=scope, definition=definition)

    async def execute_kpi(
        self, *, scope: TenantScope, kpi_id: str, version: int
    ) -> SemanticResult:
        await self._authorize(scope, "kpi", kpi_id, SemanticAction.EXECUTE)
        return await self._invoke(
            self._operations.execute_kpi, scope=scope, kpi_id=kpi_id, version=version
        )

    async def _authorize(
        self, scope: TenantScope, resource_type: str, resource_id: str, action: SemanticAction
    ) -> None:
        if not isinstance(scope, TenantScope):
            raise SemanticApiDenied
        try:
            allowed = await self._authorization.is_allowed(
                scope=scope,
                resource_type=resource_type,
                resource_id=resource_id,
                action=action,
            )
        except Exception:
            raise SemanticApiDenied from None
        if allowed is not True:
            raise SemanticApiDenied

    @staticmethod
    async def _invoke(
        operation: Callable[..., Awaitable[_Result]], **kwargs: object
    ) -> _Result:
        try:
            return await operation(**kwargs)
        except (SemanticApiNotFound, SemanticApiConflict):
            raise
        except SemanticApiDenied:
            raise
        except Exception:
            raise SemanticApiUnavailable from None
