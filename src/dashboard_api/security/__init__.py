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

__all__ = [
    "AuthorizationDenied",
    "AuthorizedSecretResolver",
    "CredentialAction",
    "CredentialReferenceAuthorizer",
    "TenantMembershipStore",
    "TenantScope",
    "VerifiedPrincipal",
    "authorize_resource_tenant",
    "resolve_tenant_scope",
]
