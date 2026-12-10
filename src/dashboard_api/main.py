"""Minimal versioned FastAPI application shell."""

from typing import Protocol
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.middleware.base import RequestResponseEndpoint

from dashboard_api.api.semantic import router as semantic_router
from dashboard_api.api.dashboard import DashboardApiServices, router as dashboard_router
from dashboard_api.api.sources import router as sources_router
from dashboard_api.api.sessions import router as sessions_router
from dashboard_api.config import Settings
from dashboard_api.errors import ERRORS, error_envelope
from dashboard_api.analytics.semantic_api import SemanticApiService
from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    TenantMembershipStore,
    VerifiedPrincipal,
    resolve_tenant_scope,
)


class TrustedAuthenticator(Protocol):
    """Adapter that validates credentials and returns only a verified subject.

    Implementations belong to the deployment and must verify issuer, audience,
    signature, expiry and revocation as appropriate. Raw client headers or
    payload identity values are not trusted principals.
    """

    async def authenticate(self, request: Request) -> VerifiedPrincipal | None: ...


def create_app(
    settings: Settings | None = None,
    *,
    dashboard_services: DashboardApiServices | None = None,
    semantic_service: SemanticApiService | None = None,
    authenticator: TrustedAuthenticator | None = None,
    memberships: TenantMembershipStore | None = None,
) -> FastAPI:
    """Create the API with explicitly injected trusted auth and service ports.

    Missing runtime ports remain unavailable and protected routes fail closed.
    No development identity, analytics backend, or synthetic successful
    service is inferred from process configuration.
    """
    application_settings = settings or Settings()
    runtime = None
    runtime_error = False
    if (
        dashboard_services is None or semantic_service is None
        or authenticator is None or memberships is None
    ) and application_settings.metadata_database_url is not None:
        try:
            from dashboard_api.runtime import create_runtime
            runtime = create_runtime(application_settings)
            dashboard_services = dashboard_services or runtime.dashboards
            semantic_service = semantic_service or runtime.semantic
            authenticator = authenticator or runtime.authenticator
            memberships = memberships or runtime.memberships
        except Exception:
            # Startup may continue for liveness; readiness and dependent routes
            # remain unavailable without revealing configuration details.
            runtime_error = True

    @asynccontextmanager
    async def lifespan(_application):
        yield
        if runtime is not None:
            await runtime.close()

    application = FastAPI(
        title=application_settings.service_name, version="1.0.0", lifespan=lifespan
    )
    application.include_router(semantic_router)
    application.include_router(dashboard_router)
    application.include_router(sources_router)
    application.include_router(sessions_router)
    if semantic_service is not None:
        application.state.semantic_api_service = semantic_service
    if dashboard_services is not None:
        # Explicitly supplied adapters only; no synthetic or production backend
        # is inferred from environment settings.
        application.state.dashboard_api_services = dashboard_services
    if runtime is not None:
        application.state.source_api_service = runtime.sources
        application.state.session_authenticator = runtime.authenticator
        application.state.session_store = runtime.session_store
    application.state.runtime_services = runtime
    application.state.runtime_configuration_error = runtime_error

    @application.middleware("http")
    async def add_request_id(
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        request_id = str(uuid4())
        request.state.request_id = request_id
        request.state.tenant_scope = None
        request.state.authenticated_session = None
        if (
            request.url.path != "/api/v1/health"
            and authenticator is not None
            and memberships is not None
        ):
            try:
                authentication = await authenticator.authenticate(request)
                request.state.authenticated_session = authentication
                principal = getattr(authentication, "principal", authentication)
                raw_selector = request.headers.get("x-tenant-id")
                selector = UUID(raw_selector) if raw_selector is not None else None
                request.state.tenant_scope = await resolve_tenant_scope(
                    principal=principal,
                    tenant_selector=selector,
                    memberships=memberships,
                )
            except (AuthorizationDenied, ValueError):
                # Missing/invalid identity or selector never installs scope.
                request.state.tenant_scope = None
            except Exception:
                # Identity and membership outages fail closed without leaking
                # provider or database diagnostics to the client.
                request.state.tenant_scope = None
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @application.get("/api/v1/health", tags=["system"])
    async def health() -> dict[str, str]:
        """Report process liveness without probing external systems."""
        return {"status": "ok"}

    @application.get("/api/v1/ready", tags=["system"])
    async def ready() -> JSONResponse:
        """Probe configured metadata and analytical database connections."""
        current = getattr(application.state, "runtime_services", None)
        if current is None or application.state.runtime_configuration_error:
            return JSONResponse(status_code=503, content={"status": "unavailable"})
        if not await current.ready():
            return JSONResponse(status_code=503, content={"status": "unavailable"})
        return JSONResponse(status_code=200, content={"status": "ready"})

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        del exc
        request_id = getattr(request.state, "request_id", str(uuid4()))
        api_error = ERRORS[422]
        return JSONResponse(
            status_code=422,
            content=error_envelope(
                code=api_error.code,
                message_key=api_error.message_key,
                request_id=request_id,
            ),
        )

    @application.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = getattr(request.state, "request_id", str(uuid4()))
        api_error = ERRORS.get(exc.status_code)
        if api_error is None:
            code, message_key, retryable = "INTERNAL_ERROR", "errors.internal", False
        else:
            code, message_key, retryable = api_error.code, api_error.message_key, api_error.retryable
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(
                code=code,
                message_key=message_key,
                request_id=request_id,
                retryable=retryable,
            ),
            headers=exc.headers,
        )

    @application.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        del exc
        request_id = getattr(request.state, "request_id", str(uuid4()))
        return JSONResponse(
            status_code=500,
            content=error_envelope(
                code="INTERNAL_ERROR",
                message_key="errors.internal",
                request_id=request_id,
            ),
            headers={"X-Request-ID": request_id},
        )

    return application


app = create_app()
