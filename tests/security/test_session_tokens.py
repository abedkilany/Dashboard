"""Opaque bearer lifecycle boundary tests; authored for later authorized runs."""

import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from starlette.requests import Request

from dashboard_api.security.session_tokens import (
    AuthenticatedSession,
    OpaqueBearerAuthenticator,
    digest_session_token,
    mint_session_token,
)
from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    TenantScope,
    VerifiedPrincipal,
    resolve_tenant_scope,
)


def run(awaitable):
    return asyncio.run(awaitable)


def test_minted_token_has_at_least_256_bits_and_only_digest_is_lookup_key():
    token = mint_session_token()
    digest = digest_session_token(token)

    assert len(token) >= 40
    assert len(digest) == 64
    assert digest == hashlib.sha256(token.encode("ascii")).hexdigest()
    assert token != digest
    with pytest.raises(ValueError):
        mint_session_token(entropy_bytes=31)


def test_bearer_authenticator_uses_digest_and_never_retains_raw_token():
    tenant_id = uuid4()
    token = mint_session_token()

    class Store:
        digest = None

        async def lookup_digest(self, token_digest):
            self.digest = token_digest
            return AuthenticatedSession(
                principal=VerifiedPrincipal("synthetic-subject", True, tenant_id),
                tenant_id=tenant_id,
                session_id=uuid4(),
                token_digest=token_digest,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=60),
            )

        async def revoke(self, session, *, request_id):
            return True

    store = Store()
    authenticator = OpaqueBearerAuthenticator(store)
    request = Request({
        "type": "http",
        "method": "GET",
        "path": "/api/v1/dashboards",
        "headers": [(b"authorization", f"Bearer {token}".encode("ascii"))],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("test", 1),
        "scheme": "http",
    })

    session = run(authenticator.authenticate(request))

    assert session is not None
    assert session.principal.tenant_id == tenant_id
    assert session.token_digest == digest_session_token(token)
    assert store.digest == session.token_digest
    assert token not in repr(session)


def test_token_bound_tenant_is_authoritative_and_conflicting_selector_denied():
    allowed_tenant, other_tenant = uuid4(), uuid4()

    class Memberships:
        lookups = []

        async def is_active_member(self, *, subject, tenant_id):
            self.lookups.append((subject, tenant_id))
            return tenant_id == allowed_tenant

    memberships = Memberships()
    principal = VerifiedPrincipal("synthetic-subject", True, allowed_tenant)
    scope = run(resolve_tenant_scope(
        principal=principal, tenant_selector=None, memberships=memberships
    ))
    assert scope == TenantScope(allowed_tenant, "synthetic-subject")

    with pytest.raises(AuthorizationDenied):
        run(resolve_tenant_scope(
            principal=principal, tenant_selector=other_tenant, memberships=memberships
        ))
    assert memberships.lookups == [("synthetic-subject", allowed_tenant)]


def test_explicitly_unbound_legacy_principal_still_requires_membership_selector():
    tenant_id = uuid4()

    class Memberships:
        async def is_active_member(self, *, subject, tenant_id):
            return True

    with pytest.raises(AuthorizationDenied):
        run(resolve_tenant_scope(
            principal=VerifiedPrincipal("synthetic-subject", True),
            tenant_selector=None,
            memberships=Memberships(),
        ))
