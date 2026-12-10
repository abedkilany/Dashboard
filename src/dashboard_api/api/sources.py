"""Authenticated source discovery, mapping decision and sync HTTP routes.

The router deliberately accepts opaque source/dataset handles only. Source
credentials and tenant selectors are never part of these request bodies; the
composition layer resolves them from server-owned records and ``TenantScope``.
"""

from __future__ import annotations

from typing import Annotated, Literal, Protocol

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from dashboard_api.analytics.sync import SyncOutcome
from dashboard_api.discovery.catalog import CatalogPage, DiscoveryState
from dashboard_api.discovery.catalog_contract import CatalogObject, CatalogRequest
from dashboard_api.discovery.mapping import MappingErrorCode, MappingServiceError
from dashboard_api.security.tenant_authorization import TenantScope
from dashboard_api.api.semantic import server_tenant_scope

router = APIRouter(prefix="/api/v1", tags=["sources"])


class MappingDecisionRequest(BaseModel):
    """CAS approval for one exact mapping revision; no caller actor/tenant."""

    model_config = ConfigDict(extra="forbid", strict=True)

    approved: bool
    expected_revision: int = Field(ge=1)
    expected_token: str = Field(min_length=1, max_length=256)


class MappingCreateRequest(BaseModel):
    """Manually bind one discovered field to an authorized semantic target."""

    model_config = ConfigDict(extra="forbid", strict=True)

    source_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
    source_revision: int = Field(ge=1)
    object_id: str = Field(min_length=1, max_length=128)
    field_id: str = Field(min_length=1, max_length=128)
    schema_fingerprint: str = Field(min_length=1, max_length=128)
    target_id: str = Field(min_length=1, max_length=128)
    request_id: str = Field(min_length=1, max_length=128)


class SourceRegistrationRequest(BaseModel):
    """Bind an already-provisioned opaque secret reference to a tenant source."""

    model_config = ConfigDict(extra="forbid", strict=True)

    source_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$")
    display_name: str = Field(min_length=1, max_length=128)
    engine: Literal["postgresql"]
    secret_ref: str = Field(
        min_length=10,
        max_length=256,
        pattern=r"^secret://[A-Za-z0-9._/-]+$",
    )
    read_only: Literal[True]

    @field_validator("secret_ref")
    @classmethod
    def reference_has_no_path_traversal(cls, value: str) -> str:
        segments = value.removeprefix("secret://").split("/")
        if "\\" in value or any(segment in {"", ".", ".."} for segment in segments):
            raise ValueError("secret reference is invalid")
        return value


class RegisteredSourceResponse(BaseModel):
    """Safe source metadata. The opaque secret reference is never echoed."""

    model_config = ConfigDict(extra="forbid", strict=True)

    source_id: str
    display_name: str
    engine: Literal["postgresql"]
    revision: int = Field(ge=1)
    read_only: Literal[True]


class MappingDecisionResponse(BaseModel):
    """Sanitized current mapping decision state."""

    model_config = ConfigDict(extra="forbid", strict=True)

    mapping_id: str
    revision: int = Field(ge=1)
    state: str
    expected_token: str


class SyncRequest(BaseModel):
    """Select a server-owned mapped dataset for one bounded sync page."""

    model_config = ConfigDict(extra="forbid", strict=True)

    dataset_id: str = Field(min_length=1, max_length=128)


class SourceDiscoveryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    source_id: str
    source_revision: int = Field(ge=1)
    state: DiscoveryState
    objects: tuple[CatalogObject, ...]
    next_page_token: str | None = None
    exact_object_ids: tuple[str, ...] = ()

    @classmethod
    def from_page(cls, page: CatalogPage) -> SourceDiscoveryResponse:
        return cls(
            source_id=page.source_id,
            source_revision=page.source_revision,
            state=page.state,
            objects=page.items,
            next_page_token=page.next_page_token,
            exact_object_ids=page.exact_object_ids,
        )


class SourceApiService(Protocol):
    """Composition port implemented with current tenant-scoped services.

    Implementations load source identity and secret references server-side,
    authorize each connector call, recheck current mapping action grants, and
    resolve datasets from approved mappings. No method accepts credential
    values or a tenant ID from the client.
    """

    async def register_source(
        self, *, scope: TenantScope, source_id: str, display_name: str,
        engine: str, secret_ref: str, read_only: bool,
    ) -> RegisteredSourceResponse: ...

    async def discover(
        self, *, scope: TenantScope, source_id: str, request: CatalogRequest,
        page_token: str | None,
    ) -> CatalogPage: ...

    async def decide_mapping(
        self, *, scope: TenantScope, mapping_id: str, expected_revision: int,
        expected_token: str,
        approve: bool,
    ) -> MappingDecisionResponse: ...

    async def create_mapping(
        self, *, scope: TenantScope, source_id: str, source_revision: int,
        object_id: str, field_id: str, schema_fingerprint: str,
        target_id: str, request_id: str,
    ) -> MappingDecisionResponse: ...

    async def sync_dataset(
        self, *, scope: TenantScope, source_id: str, dataset_id: str,
    ) -> SyncOutcome: ...

    async def sync_status(
        self, *, scope: TenantScope, sync_id: str,
    ) -> SyncOutcome: ...


async def source_api_service(request: Request) -> SourceApiService:
    service = getattr(request.app.state, "source_api_service", None)
    if service is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return service


ScopeDep = Annotated[TenantScope, Depends(server_tenant_scope)]
ServiceDep = Annotated[SourceApiService, Depends(source_api_service)]
SourceId = Annotated[str, Path(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")]


def _raise_mapping_http_error(error: MappingServiceError) -> None:
    if error.code is MappingErrorCode.INVALID:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY) from None
    if error.code is MappingErrorCode.NOT_FOUND:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    if error.code in {MappingErrorCode.DENIED, MappingErrorCode.TARGET_INVALID}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    if error.code in {MappingErrorCode.CONFLICT, MappingErrorCode.STALE}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.post("/sources", response_model=RegisteredSourceResponse, status_code=201)
async def register_source(
    body: SourceRegistrationRequest,
    scope: ScopeDep,
    service: ServiceDep,
) -> RegisteredSourceResponse:
    """Register a read-only source by opaque reference; never accept credentials."""
    try:
        return await service.register_source(
            scope=scope,
            source_id=body.source_id,
            display_name=body.display_name,
            engine=body.engine,
            secret_ref=body.secret_ref,
            read_only=body.read_only,
        )
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except RuntimeError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.post("/sources/{source_id}/discover", response_model=SourceDiscoveryResponse)
async def discover_source(
    source_id: SourceId,
    scope: ScopeDep,
    service: ServiceDep,
    request: CatalogRequest,
    page_token: Annotated[str | None, Query(max_length=2048)] = None,
) -> SourceDiscoveryResponse:
    """Discover schema metadata without reading customer rows."""
    try:
        page = await service.discover(
            scope=scope, source_id=source_id, request=request, page_token=page_token
        )
    except HTTPException:
        raise
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None
    if page.tenant_id != scope.tenant_id or page.source_id != source_id:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return SourceDiscoveryResponse.from_page(page)


@router.get("/sources/{source_id}/catalog", response_model=SourceDiscoveryResponse)
async def read_source_catalog(
    source_id: SourceId,
    scope: ScopeDep,
    service: ServiceDep,
    page_token: Annotated[str | None, Query(max_length=2048)] = None,
) -> SourceDiscoveryResponse:
    """Read the current bounded catalog page for a registered source."""
    return await discover_source(
        source_id=source_id,
        scope=scope,
        service=service,
        request=CatalogRequest(),
        page_token=page_token,
    )


@router.put(
    "/mappings/{mapping_id}/decision", response_model=MappingDecisionResponse
)
async def decide_mapping(
    mapping_id: Annotated[str, Path(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")],
    decision: MappingDecisionRequest,
    scope: ScopeDep,
    service: ServiceDep,
) -> MappingDecisionResponse:
    """Approve an exact mapping revision using a server-authorized CAS."""
    if not decision.approved:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    try:
        return await service.decide_mapping(
            scope=scope,
            mapping_id=mapping_id,
            expected_revision=decision.expected_revision,
            expected_token=decision.expected_token,
            approve=True,
        )
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except MappingServiceError as error:
        _raise_mapping_http_error(error)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except RuntimeError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.post("/mappings", response_model=MappingDecisionResponse, status_code=201)
async def create_mapping(
    body: MappingCreateRequest,
    scope: ScopeDep,
    service: ServiceDep,
) -> MappingDecisionResponse:
    """Create an auditable draft after re-resolving catalog and target grants."""
    try:
        return await service.create_mapping(
            scope=scope,
            source_id=body.source_id,
            source_revision=body.source_revision,
            object_id=body.object_id,
            field_id=body.field_id,
            schema_fingerprint=body.schema_fingerprint,
            target_id=body.target_id,
            request_id=body.request_id,
        )
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except MappingServiceError as error:
        _raise_mapping_http_error(error)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except RuntimeError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.post("/sources/{source_id}/sync", response_model=SyncOutcome)
async def sync_source_dataset(
    source_id: SourceId,
    body: SyncRequest,
    scope: ScopeDep,
    service: ServiceDep,
) -> SyncOutcome:
    """Run one bounded sync page for a currently approved mapped dataset."""
    try:
        return await service.sync_dataset(
            scope=scope, source_id=source_id, dataset_id=body.dataset_id
        )
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.get("/sync/{sync_id}", response_model=SyncOutcome)
async def read_sync_status(
    sync_id: Annotated[str, Path(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")],
    scope: ScopeDep,
    service: ServiceDep,
) -> SyncOutcome:
    """Return dataset checkpoint status; ``sync_id`` is the catalog dataset ID.

    SyncOutcome currently has no separate run journal/identifier. This route
    therefore resolves the caller's opaque catalog object handle and returns
    its current approved mapping revision's durable checkpoint.
    """
    try:
        return await service.sync_status(scope=scope, sync_id=sync_id)
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None
