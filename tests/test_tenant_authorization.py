"""Behavior coverage for the isolated tenant authorization boundary."""

import asyncio
from uuid import UUID, uuid4

import pytest

from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    TenantMembershipStore,
    TenantScope,
    VerifiedPrincipal,
    authorize_resource_tenant,
    resolve_tenant_scope,
)


SUBJECT = "synthetic-user-1"


def resolve(
    *,
    principal: VerifiedPrincipal | None,
    tenant_selector: UUID | None,
    memberships: TenantMembershipStore,
) -> TenantScope:
    """Drive the async boundary without relying on an unpinned pytest plugin."""
    return asyncio.run(
        resolve_tenant_scope(
            principal=principal,
            tenant_selector=tenant_selector,
            memberships=memberships,
        )
    )


class MemoryMemberships:
    """Small synthetic authoritative membership store for boundary tests."""

    def __init__(self, pairs: set[tuple[str, UUID]]) -> None:
        self.pairs = pairs
        self.lookups: list[tuple[str, UUID]] = []

    async def is_active_member(self, *, subject: str, tenant_id: UUID) -> bool:
        self.lookups.append((subject, tenant_id))
        return (subject, tenant_id) in self.pairs


@pytest.mark.parametrize(
    ("principal", "selector"),
    [
        (None, uuid4()),
        (VerifiedPrincipal(subject=SUBJECT, verified=False), uuid4()),
        (VerifiedPrincipal(subject="", verified=True), uuid4()),
        (VerifiedPrincipal(subject=17, verified=True), uuid4()),  # type: ignore[arg-type]
        (VerifiedPrincipal(subject=UUID(int=1), verified=True), uuid4()),  # type: ignore[arg-type]
        (VerifiedPrincipal(subject=SUBJECT, verified=True), None),
        (VerifiedPrincipal(subject=SUBJECT, verified=True), "tenant-a"),  # type: ignore[arg-type]
    ],
)
def test_missing_or_unverified_identity_and_selector_fail_closed(
    principal: VerifiedPrincipal | None,
    selector: UUID | None,
) -> None:
    memberships = MemoryMemberships(set())

    with pytest.raises(AuthorizationDenied):
        resolve(
            principal=principal,
            tenant_selector=selector,
            memberships=memberships,
        )

    assert memberships.lookups == []


@pytest.mark.parametrize("member", [False, True])
def test_membership_decision_controls_scope(member: bool) -> None:
    tenant = uuid4()
    memberships = MemoryMemberships({(SUBJECT, tenant)} if member else set())

    if member:
        scope = resolve(
            principal=VerifiedPrincipal(subject=SUBJECT, verified=True),
            tenant_selector=tenant,
            memberships=memberships,
        )
        assert scope == TenantScope(tenant_id=tenant, subject=SUBJECT)
    else:
        with pytest.raises(AuthorizationDenied):
            resolve(
                principal=VerifiedPrincipal(subject=SUBJECT, verified=True),
                tenant_selector=tenant,
                memberships=memberships,
            )

    assert memberships.lookups == [(SUBJECT, tenant)]


def test_client_selector_cannot_spoof_another_tenant() -> None:
    authorized_tenant, spoofed_tenant = uuid4(), uuid4()
    memberships = MemoryMemberships({(SUBJECT, authorized_tenant)})

    with pytest.raises(AuthorizationDenied):
        resolve(
            principal=VerifiedPrincipal(subject=SUBJECT, verified=True),
            tenant_selector=spoofed_tenant,
            memberships=memberships,
        )

    assert memberships.lookups == [(SUBJECT, spoofed_tenant)]


def test_revoked_membership_is_denied_on_next_resolution() -> None:
    tenant = uuid4()
    memberships = MemoryMemberships({(SUBJECT, tenant)})
    principal = VerifiedPrincipal(subject=SUBJECT, verified=True)

    first_scope = resolve(
        principal=principal,
        tenant_selector=tenant,
        memberships=memberships,
    )
    memberships.pairs.clear()

    with pytest.raises(AuthorizationDenied):
        resolve(
            principal=principal,
            tenant_selector=tenant,
            memberships=memberships,
        )

    assert first_scope.tenant_id == tenant
    assert len(memberships.lookups) == 2


def test_resource_access_is_limited_to_resolved_tenant() -> None:
    tenant, other_tenant = uuid4(), uuid4()
    scope = TenantScope(tenant_id=tenant, subject=SUBJECT)

    authorize_resource_tenant(scope=scope, resource_tenant_id=tenant)
    with pytest.raises(AuthorizationDenied):
        authorize_resource_tenant(scope=scope, resource_tenant_id=other_tenant)


def test_membership_store_failure_denies_without_leaking_error() -> None:
    class UnavailableStore:
        async def is_active_member(self, *, subject: str, tenant_id: UUID) -> bool:
            raise RuntimeError("synthetic backend detail")

    with pytest.raises(AuthorizationDenied, match="tenant access denied"):
        resolve(
            principal=VerifiedPrincipal(subject=SUBJECT, verified=True),
            tenant_selector=uuid4(),
            memberships=UnavailableStore(),
        )


@pytest.mark.parametrize("result", [1, "true", None])
def test_non_boolean_membership_result_fails_closed(result: object) -> None:
    class MalformedStore:
        async def is_active_member(self, *, subject: str, tenant_id: UUID) -> bool:
            return result  # type: ignore[return-value]

    with pytest.raises(AuthorizationDenied, match="tenant access denied"):
        resolve(
            principal=VerifiedPrincipal(subject=SUBJECT, verified=True),
            tenant_selector=uuid4(),
            memberships=MalformedStore(),
        )


def test_resource_boundary_rejects_untrusted_scope_object() -> None:
    with pytest.raises(AuthorizationDenied, match="resource access denied"):
        authorize_resource_tenant(scope=object(), resource_tenant_id=uuid4())  # type: ignore[arg-type]
