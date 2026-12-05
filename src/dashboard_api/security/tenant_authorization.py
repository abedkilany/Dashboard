"""Fail closed tenant authorization primitives.

The caller must pass a principal produced by trusted server-side authentication
and a membership store backed by current server-side membership state. A
client supplied tenant identifier is only a selector: it grants no authority
until the membership store confirms it for the verified subject.
"""

from __future__ import annotations

from dataclasses import dataclass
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


class TenantMembershipStore(Protocol):
    """Authoritative, current tenant membership lookup."""

    async def is_active_member(self, *, subject: str, tenant_id: UUID) -> bool:
        """Return true only for a current active membership."""


@dataclass(frozen=True, slots=True)
class TenantScope:
    """Tenant context established after identity and membership checks."""

    tenant_id: UUID
    subject: str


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
        or not principal.subject
        or tenant_selector is None
    ):
        raise AuthorizationDenied("tenant access denied")

    try:
        allowed = await memberships.is_active_member(
            subject=principal.subject,
            tenant_id=tenant_selector,
        )
    except Exception as exc:
        # Store outages and malformed results must never degrade to access.
        raise AuthorizationDenied("tenant access denied") from exc

    if allowed is not True:
        raise AuthorizationDenied("tenant access denied")

    return TenantScope(tenant_id=tenant_selector, subject=principal.subject)


def authorize_resource_tenant(*, scope: TenantScope, resource_tenant_id: UUID) -> None:
    """Deny access to an object that is not owned by the authorized tenant."""

    if not isinstance(scope, TenantScope) or scope.tenant_id != resource_tenant_id:
        raise AuthorizationDenied("resource access denied")
