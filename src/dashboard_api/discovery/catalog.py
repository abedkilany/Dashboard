"""Safe, bounded source catalog discovery over connector supplied pages."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
import json
from typing import Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from dashboard_api.connectors.contract import (
    ConnectorError,
    ConnectorErrorCode,
    MetadataObjectType,
    OperationResult,
    SourceIdentity,
    validate_result,
)
from dashboard_api.connectors.limits import ConnectorLimits
from dashboard_api.security.tenant_authorization import TenantScope


class CatalogRequest(BaseModel):
    """Select a catalog scope. Schema omission requests schema enumeration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str | None = Field(default=None, min_length=1, max_length=128)


class CatalogObject(BaseModel):
    """Value-free normalized object summary."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str = Field(min_length=1, max_length=128)
    object_name: str = Field(min_length=1, max_length=128)
    object_type: MetadataObjectType
    row_query_supported: bool
    object_id: str = Field(pattern=r"^cat1_[a-f0-9]{64}$")
    fingerprint: str = Field(pattern=r"^fp1_[a-f0-9]{64}$")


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
        ordered = tuple(sorted(items, key=lambda item: (item.schema_name, item.object_name)))
        if items != ordered or len({(item.schema_name, item.object_name) for item in items}) != len(items):
            raise ConnectorError(ConnectorErrorCode.INTERNAL)
        return CatalogPage(
            tenant_id=scope.tenant_id, source_id=source.source_id,
            source_revision=source_revision, items=items,
            next_page_token=result.next_page_token,
            state=(
                DiscoveryState.PRESENT if items or result.next_page_token
                else DiscoveryState.ABSENT if request.schema_name is not None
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


def catalog_identity(*, schema_name: str, object_name: str, object_type: str) -> tuple[str, str]:
    """Return versioned stable identifiers derived only from normalized metadata."""

    material = json.dumps(
        ["catalog-v1", schema_name, object_name, object_type],
        ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    digest = sha256(material).hexdigest()
    return f"cat1_{digest}", f"fp1_{digest}"
