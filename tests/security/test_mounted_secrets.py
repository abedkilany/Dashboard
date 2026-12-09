"""Mounted secret access tests using synthetic non-credential content."""

import asyncio
from uuid import uuid4

import pytest

from dashboard_api.connectors.contract import SourceIdentity
from dashboard_api.connectors.source_lifecycle import SourceConfiguration
from dashboard_api.security.mounted_secrets import PostgresAuthorizedSecretResolver
from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    CredentialAction,
    TenantScope,
)


def run(awaitable):
    return asyncio.run(awaitable)


def test_secret_resolution_requires_exact_current_binding_and_live_grant(tmp_path):
    tenant_id = uuid4()
    scope = TenantScope(tenant_id, "synthetic-subject")
    secret_ref = "secret://source-config"
    configuration = SourceConfiguration(
        tenant_id=tenant_id,
        identity=SourceIdentity(
            source_id="synthetic-source",
            engine="postgresql",
            secret_ref=secret_ref,
            read_only=True,
        ),
        revision=2,
        display_name="Synthetic source",
    )

    class Repository:
        async def get(self, *, tenant_id, source_id):
            return configuration if tenant_id == configuration.tenant_id and source_id == "synthetic-source" else None

    class Authorizer:
        allowed = True
        calls = []

        async def is_authorized(self, *, scope, source_id, secret_ref, action):
            self.calls.append((scope, source_id, secret_ref, action))
            return self.allowed

    authorizer = Authorizer()
    secret_file = tmp_path / str(tenant_id) / "synthetic-source" / "2" / "source-config"
    secret_file.parent.mkdir(parents=True)
    secret_file.write_text("synthetic-connection-setting", encoding="utf-8")
    secret_file.chmod(0o600)
    resolver = PostgresAuthorizedSecretResolver(
        repository=Repository(), credential_authorizer=authorizer, root=tmp_path
    )

    resolved = run(resolver.resolve_for_source(
        scope=scope,
        source_id="synthetic-source",
        source_revision=2,
        secret_ref=secret_ref,
    ))
    assert resolved == "synthetic-connection-setting"
    assert authorizer.calls == [(scope, "synthetic-source", secret_ref, CredentialAction.RESOLVE)]

    authorizer.allowed = False
    with pytest.raises(AuthorizationDenied):
        run(resolver.resolve_for_source(
            scope=scope,
            source_id="synthetic-source",
            source_revision=2,
            secret_ref=secret_ref,
        ))


@pytest.mark.parametrize(
    ("source_revision", "secret_ref"),
    [(1, "secret://source-config"), (2, "secret://../outside")],
)
def test_secret_resolution_denies_stale_revision_and_traversal(tmp_path, source_revision, secret_ref):
    tenant_id = uuid4()
    scope = TenantScope(tenant_id, "synthetic-subject")
    configuration = SourceConfiguration(
        tenant_id=tenant_id,
        identity=SourceIdentity(
            source_id="synthetic-source",
            engine="postgresql",
            secret_ref="secret://source-config",
        ),
        revision=2,
    )

    class Repository:
        async def get(self, *, tenant_id, source_id):
            return configuration

    class Authorizer:
        async def is_authorized(self, **kwargs):
            return True

    resolver = PostgresAuthorizedSecretResolver(
        repository=Repository(), credential_authorizer=Authorizer(), root=tmp_path
    )
    with pytest.raises(AuthorizationDenied):
        run(resolver.resolve_for_source(
            scope=scope,
            source_id="synthetic-source",
            source_revision=source_revision,
            secret_ref=secret_ref,
        ))
