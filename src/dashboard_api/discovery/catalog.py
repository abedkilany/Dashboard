"""Safe, bounded source catalog discovery over connector supplied pages."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
from typing import Protocol
from uuid import UUID

from dashboard_api.connectors.contract import (
    ConnectorError,
    ConnectorErrorCode,
    OperationResult,
    SourceIdentity,
    validate_result,
)
from dashboard_api.connectors.limits import ConnectorLimits
from dashboard_api.security.tenant_authorization import TenantScope
from .catalog_contract import CatalogField, CatalogObject, CatalogObjectType, CatalogRequest, field_identity


class DiscoveryState(StrEnum):
    PRESENT = "present"
    ABSENT = "absent"
    UNSUPPORTED = "unsupported"
    UNAVAILABLE = "unavailable"
    EMPTY = "empty"


@dataclass(frozen=True)
class CatalogPage:
    tenant_id: UUID
    source_id: str
    source_revision: int
    items: tuple[CatalogObject, ...]
    next_page_token: str | None
    state: DiscoveryState = DiscoveryState.PRESENT


class CatalogAdapter(Protocol):
    """Connector catalog operation; implementations own source authorization."""

    async def discover_catalog(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        request: CatalogRequest,
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult: ...


class CatalogDiscovery:
    """Tenant qualified facade that validates and labels connector pages."""

    def __init__(self, adapter: CatalogAdapter) -> None:
        self._adapter = adapter

    async def page(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        request: CatalogRequest,
        page_token: str | None = None,
        limits: ConnectorLimits | None = None,
    ) -> CatalogPage:
        if not isinstance(scope, TenantScope) or type(source_revision) is not int or source_revision < 1:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        limits = limits or ConnectorLimits()
        result = await self._adapter.discover_catalog(
            source, scope=scope, source_revision=source_revision, request=request,
            page_token=page_token, limits=limits,
        )
        validate_result(result, limits)
        items = tuple(CatalogObject.model_validate(item) for item in result.rows)
        expected_schema = request.schema_name
        if expected_schema is not None and any(item.schema_name != expected_schema for item in items):
            raise ConnectorError(ConnectorErrorCode.INTERNAL)
        expected_object = request.object_name
        if expected_object is not None and any(item.object_name != expected_object for item in items):
            raise ConnectorError(ConnectorErrorCode.INTERNAL)
        ordered = tuple(sorted(items, key=lambda item: (item.schema_name, item.object_name)))
        if items != ordered or len({(item.schema_name, item.object_name) for item in items}) != len(items):
            raise ConnectorError(ConnectorErrorCode.INTERNAL)
        # IDs are handles only; adding authorized scope makes them non-portable
        # across tenants, sources, or source revisions. PostgreSQL rechecks
        # credential authorization per operation, but metadata grants are
        # constructor/config snapshots and dynamic revocation is not enforced
        # uniformly. Numeric offset tokens are unsigned and do not attest
        # dynamic revocation between calls (DEBT-04 remains open).
        scoped_items = tuple(item.model_copy(update={
            "object_id": "cat2_" + sha256(
                f"{scope.tenant_id}:{source.source_id}:{source_revision}:{item.object_id}".encode("utf-8")
            ).hexdigest()
        }) for item in items)
        scoped_items = tuple(item.model_copy(update={
            "fields": tuple(field.model_copy(update={
                "field_id": field_identity(tenant_id=str(scope.tenant_id), source_id=source.source_id,
                                           source_revision=source_revision, object_id=item.object_id, name=field.name)
            }) for field in item.fields)
        }) for item in scoped_items)
        return CatalogPage(
            tenant_id=scope.tenant_id, source_id=source.source_id,
            source_revision=source_revision, items=scoped_items,
            next_page_token=result.next_page_token,
            state=(
                DiscoveryState.UNSUPPORTED
                if request.schema_name is not None and request.object_name is not None
                and len(items) == 1 and items[0].object_type is CatalogObjectType.UNSUPPORTED
                else DiscoveryState.PRESENT if items or result.next_page_token
                else DiscoveryState.ABSENT if request.schema_name is not None and request.object_name is not None
                else DiscoveryState.EMPTY
            ),
        )


def state_for_error(error: ConnectorError) -> DiscoveryState:
    """Map stable connector outcomes without exposing driver diagnostics."""

    if error.code == ConnectorErrorCode.UNSUPPORTED_CAPABILITY:
        return DiscoveryState.UNSUPPORTED
    if error.code in (ConnectorErrorCode.SOURCE_UNAVAILABLE, ConnectorErrorCode.DEADLINE_EXCEEDED):
        return DiscoveryState.UNAVAILABLE
    raise error
