"""Synthetic cross-service tenant and least-privilege boundary cases; NOT_RUN."""

import asyncio
from uuid import UUID, uuid4

import pytest

from dashboard_api.connectors import (
    ConnectorError,
    ConnectorErrorCode,
    ConnectorLimits,
    SourceAction,
    SourceAuditEvent,
    SourceConfiguration,
    SourceIdentity,
    SourceLifecycle,
)
from dashboard_api.connectors.postgresql import MetadataRequest, PostgresConnector
from dashboard_api.security.tenant_authorization import CredentialAction, TenantScope


SUBJECT = "synthetic-cross-service-user"
SECRET_REF = "secret://synthetic/cross-service-source"
SOURCE_ID = "synthetic-cross-service-source"


def run(coroutine):
    return asyncio.run(coroutine)


class SyntheticPolicyStore:
    """One synthetic policy boundary shared by lifecycle and connector services."""

    def __init__(self, *, allowed: set[tuple[UUID, str, CredentialAction]]) -> None:
        self.allowed = allowed
        self.calls: list[tuple[UUID, str, str, CredentialAction]] = []

    async def is_authorized(self, *, scope, source_id, secret_ref, action) -> bool:
        self.calls.append((scope.tenant_id, source_id, secret_ref, action))
        return (scope.tenant_id, source_id, action) in self.allowed


class SyntheticRepository:
    def __init__(self) -> None:
        self.items: dict[tuple[UUID, str], SourceConfiguration] = {}
        self.events: list[SourceAuditEvent] = []

    async def get(self, *, tenant_id: UUID, source_id: str):
        return self.items.get((tenant_id, source_id))

    async def create_with_audit(self, *, configuration, event) -> bool:
        key = (configuration.tenant_id, configuration.identity.source_id)
        if key in self.items:
            return False
        self.items[key] = configuration
        self.events.append(event)
        return True

    async def mutate_with_audit(self, *, tenant_id, source_id, expected_revision, replacement, event):
        key = (tenant_id, source_id)
        current = self.items.get(key)
        if current is None or current.revision != expected_revision:
            return False
        if replacement is None:
            del self.items[key]
        else:
            self.items[key] = replacement
        self.events.append(event)
        return True


class SyntheticResolver:
    def __init__(self) -> None:
        self.calls = []

    async def resolve_for_source(self, *, scope, source_id, source_revision, secret_ref):
        self.calls.append((scope, source_id, source_revision, secret_ref))
        raise AssertionError("secret resolution must not happen without RESOLVE permission")


def test_bind_permission_does_not_grant_secret_resolution_across_services() -> None:
    tenant_id = uuid4()
    scope = TenantScope(tenant_id=tenant_id, subject=SUBJECT)
    policy = SyntheticPolicyStore(
        allowed={(tenant_id, SOURCE_ID, CredentialAction.BIND)}
    )
    repository = SyntheticRepository()
    lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
    source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)

    created = run(lifecycle.create(scope=scope, identity=source))
    assert created.revision == 1
    assert repository.events[-1].action is SourceAction.CREATED

    resolver = SyntheticResolver()
    connections: list[str] = []

    async def connect(conninfo: str):
        connections.append(conninfo)
        raise AssertionError("connection must not open without RESOLVE permission")

    connector = PostgresConnector(
        secrets=resolver,
        credential_authorizer=policy,
        connect=connect,
    )
    with pytest.raises(ConnectorError) as denied:
        run(
            connector.read_page(
                source,
                scope=scope,
                source_revision=created.revision,
                query=MetadataRequest(schema_name="public"),
                page_token=None,
                limits=ConnectorLimits(),
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert [call[-1] for call in policy.calls] == [
        CredentialAction.BIND,
        CredentialAction.RESOLVE,
    ]
    assert policy.calls[0][:3] == (tenant_id, SOURCE_ID, SECRET_REF)
    assert policy.calls[1][:3] == (tenant_id, SOURCE_ID, SECRET_REF)
    assert resolver.calls == []
    assert connections == []
    assert repository.items[(tenant_id, SOURCE_ID)] == created


def test_other_tenant_cannot_use_a_source_created_for_same_subject() -> None:
    owner_tenant, other_tenant = uuid4(), uuid4()
    owner_scope = TenantScope(tenant_id=owner_tenant, subject=SUBJECT)
    other_scope = TenantScope(tenant_id=other_tenant, subject=SUBJECT)
    policy = SyntheticPolicyStore(
        allowed={(owner_tenant, SOURCE_ID, CredentialAction.BIND),
                 (owner_tenant, SOURCE_ID, CredentialAction.RESOLVE)}
    )
    repository = SyntheticRepository()
    lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
    source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)
    created = run(lifecycle.create(scope=owner_scope, identity=source))
    resolver = SyntheticResolver()
    connections: list[str] = []

    async def connect(conninfo: str):
        connections.append(conninfo)
        raise AssertionError("foreign tenant must not open a connection")

    connector = PostgresConnector(secrets=resolver, credential_authorizer=policy, connect=connect)
    with pytest.raises(ConnectorError) as denied:
        run(
            connector.read_page(
                source,
                scope=other_scope,
                source_revision=created.revision,
                query=MetadataRequest(schema_name="public"),
                page_token=None,
                limits=ConnectorLimits(),
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert repository.items[(owner_tenant, SOURCE_ID)].tenant_id == owner_tenant
    assert [event.action for event in repository.events] == [SourceAction.CREATED]
    assert policy.calls[-1][0] == other_tenant
    assert policy.calls[-1][-1] is CredentialAction.RESOLVE
    assert resolver.calls == []
    assert connections == []


def test_revoked_permission_is_rechecked_before_secret_resolution() -> None:
    tenant_id = uuid4()
    scope = TenantScope(tenant_id=tenant_id, subject=SUBJECT)
    policy = SyntheticPolicyStore(
        allowed={(tenant_id, SOURCE_ID, CredentialAction.BIND),
                 (tenant_id, SOURCE_ID, CredentialAction.RESOLVE)}
    )
    repository = SyntheticRepository()
    lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
    source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)
    created = run(lifecycle.create(scope=scope, identity=source))
    policy.allowed.remove((tenant_id, SOURCE_ID, CredentialAction.RESOLVE))

    resolver = SyntheticResolver()
    connector = PostgresConnector(
        secrets=resolver,
        credential_authorizer=policy,
        connect=lambda _: pytest.fail("revoked permission must prevent connection"),
    )
    with pytest.raises(ConnectorError) as denied:
        run(
            connector.read_page(
                source,
                scope=scope,
                source_revision=created.revision,
                query=MetadataRequest(schema_name="public"),
                page_token=None,
                limits=ConnectorLimits(),
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert resolver.calls == []


def test_authorization_service_failure_denies_connector_without_secret_access() -> None:
    tenant_id = uuid4()
    scope = TenantScope(tenant_id=tenant_id, subject=SUBJECT)

    class FailingOnResolvePolicy(SyntheticPolicyStore):
        async def is_authorized(self, *, scope, source_id, secret_ref, action) -> bool:
            if action is CredentialAction.RESOLVE:
                raise RuntimeError("synthetic policy backend detail")
            return await super().is_authorized(
                scope=scope, source_id=source_id, secret_ref=secret_ref, action=action
            )

    policy = FailingOnResolvePolicy(
        allowed={(tenant_id, SOURCE_ID, CredentialAction.BIND)}
    )
    repository = SyntheticRepository()
    lifecycle = SourceLifecycle(repository=repository, credential_authorizer=policy)
    source = SourceIdentity(source_id=SOURCE_ID, engine="postgresql", secret_ref=SECRET_REF)
    created = run(lifecycle.create(scope=scope, identity=source))
    resolver = SyntheticResolver()
    connector = PostgresConnector(
        secrets=resolver,
        credential_authorizer=policy,
        connect=lambda _: pytest.fail("authorization backend failure must prevent connection"),
    )

    with pytest.raises(ConnectorError) as denied:
        run(
            connector.read_page(
                source,
                scope=scope,
                source_revision=created.revision,
                query=MetadataRequest(schema_name="public"),
                page_token=None,
                limits=ConnectorLimits(),
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert resolver.calls == []
