"""Fail closed tenant authorization primitives.

The caller must pass a principal produced by trusted server-side authentication
and a membership store backed by current server-side membership state. A
client supplied tenant identifier is only a selector: it grants no authority
until the membership store confirms it for the verified subject.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID


class AuthorizationDenied(Exception):
    """A safe, non-diagnostic authorization failure."""


@dataclass(frozen=True, slots=True)
class VerifiedPrincipal:
    """Identity established by a trusted authentication dependency.

    ``verified`` must only be set by server authentication code after
    credential/signature validation. It is explicit so unverified identity
    objects cannot accidentally pass this boundary.
    """

    subject: str
    verified: bool
    # Trusted server authentication may bind a bearer credential to its tenant.
    # A client selector can then only confirm that binding, never choose it.
    tenant_id: UUID | None = None


class TenantMembershipStore(Protocol):
    """Authoritative, current tenant membership lookup."""

    async def is_active_member(self, *, subject: str, tenant_id: UUID) -> bool:
        """Return true only for a current active membership."""


@dataclass(frozen=True, slots=True)
class TenantScope:
    """Tenant context established after identity and membership checks."""

    tenant_id: UUID
    subject: str


class CredentialAction(StrEnum):
    """Purpose for validating a tenant-owned opaque credential reference."""

    BIND = "bind"
    RESOLVE = "resolve"


class CredentialReferenceAuthorizer(Protocol):
    """Trusted lookup that checks tenant, source, reference and revocation.

    Implementations must resolve current ownership and membership state from
    server-side data. A stale scope or syntactically valid opaque reference
    alone never grants access.
    """

    async def is_authorized(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        secret_ref: str,
        action: CredentialAction,
    ) -> bool: ...


class AuthorizedSecretResolver(Protocol):
    """Resolve only after atomically rechecking current source and credential.

    Implementations must use tenant_id + source_id + revision + secret_ref to
    verify current scope membership, source ownership, current revision,
    credential binding and revocation before returning secret material.
    Resolution by reference alone is forbidden; all errors fail closed and
    must not disclose secret material.
    """

    async def resolve_for_source(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        secret_ref: str,
    ) -> str: ...


async def resolve_tenant_scope(
    *,
    principal: VerifiedPrincipal | None,
    tenant_selector: UUID | None,
    memberships: TenantMembershipStore,
) -> TenantScope:
    """Resolve a tenant scope from trusted identity and live membership.

    The selector may come from a request header or payload, but is never used
    as proof of authority. Missing identity, unverified identity, missing
    selector, denied membership, or membership-store failure denies access.
    """

    if (
        principal is None
        or not isinstance(principal, VerifiedPrincipal)
        or principal.verified is not True
        or not isinstance(principal.subject, str)
        or not principal.subject
    ):
        raise AuthorizationDenied("tenant access denied")

    if principal.tenant_id is not None:
        if not isinstance(principal.tenant_id, UUID):
            raise AuthorizationDenied("tenant access denied")
        if tenant_selector is not None and tenant_selector != principal.tenant_id:
            raise AuthorizationDenied("tenant access denied")
        resolved_tenant = principal.tenant_id
    elif isinstance(tenant_selector, UUID):
        # Compatibility path for explicitly injected trusted authenticators
        # that have not yet bound a tenant to the principal.
        resolved_tenant = tenant_selector
    else:
        raise AuthorizationDenied("tenant access denied")

    try:
        allowed = await memberships.is_active_member(
            subject=principal.subject,
            tenant_id=resolved_tenant,
        )
    except Exception as exc:
        # Store outages and malformed results must never degrade to access.
        raise AuthorizationDenied("tenant access denied") from exc

    if allowed is not True:
        raise AuthorizationDenied("tenant access denied")

    return TenantScope(tenant_id=resolved_tenant, subject=principal.subject)


def authorize_resource_tenant(*, scope: TenantScope, resource_tenant_id: UUID) -> None:
    """Deny access to an object that is not owned by the authorized tenant."""

    if not isinstance(scope, TenantScope) or scope.tenant_id != resource_tenant_id:
        raise AuthorizationDenied("resource access denied")
