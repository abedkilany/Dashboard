"""Security boundaries for server authenticated and tenant scoped work."""

from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    AuthorizedSecretResolver,
    CredentialAction,
    CredentialReferenceAuthorizer,
    TenantMembershipStore,
    TenantScope,
    VerifiedPrincipal,
    authorize_resource_tenant,
    resolve_tenant_scope,
)
from dashboard_api.security.session_tokens import (
    AuthenticatedSession,
    OpaqueBearerAuthenticator,
    PostgresOpaqueSessionStore,
)

__all__ = [
    "AuthorizationDenied",
    "AuthenticatedSession",
    "AuthorizedSecretResolver",
    "CredentialAction",
    "CredentialReferenceAuthorizer",
    "OpaqueBearerAuthenticator",
    "PostgresOpaqueSessionStore",
    "TenantMembershipStore",
    "TenantScope",
    "VerifiedPrincipal",
    "authorize_resource_tenant",
    "resolve_tenant_scope",
]
