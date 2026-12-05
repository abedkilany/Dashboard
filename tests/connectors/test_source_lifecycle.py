"""Synthetic behavior tests for tenant scoped source lifecycle policy; NOT_RUN."""

import asyncio
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from dashboard_api.connectors import (
    SourceAction,
    SourceAlreadyExists,
    SourceAuditEvent,
    SourceConfiguration,
    SourceIdentity,
    SourceLifecycle,
    SourceLifecycleError,
    SourceNotFound,
)
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_A = uuid4()
TENANT_B = uuid4()
SUBJECT = "synthetic-actor"
SECRET_ONE = "secret://synthetic/source-one"
SECRET_TWO = "secret://synthetic/source-two"


def run(coroutine):
    """Run async policy methods without requiring an unpinned pytest plugin."""
    return asyncio.run(coroutine)


class MemorySourceStore:
    """In-memory synthetic configuration and audit adapters."""

    def __init__(self) -> None:
        self.configurations: dict[str, SourceConfiguration] = {}
        self.events: list[SourceAuditEvent] = []
        self.mutations: list[str] = []

    async def get(self, *, source_id: str) -> SourceConfiguration | None:
        return self.configurations.get(source_id)

    async def create(self, configuration: SourceConfiguration) -> None:
        self.configurations[configuration.identity.source_id] = configuration
        self.mutations.append("create")

    async def save(self, configuration: SourceConfiguration) -> None:
        self.configurations[configuration.identity.source_id] = configuration
        self.mutations.append("save")

    async def delete(self, *, source_id: str) -> None:
        del self.configurations[source_id]
        self.mutations.append("delete")

    async def append(self, event: SourceAuditEvent) -> None:
        self.events.append(event)


def scope(tenant_id: UUID = TENANT_A) -> TenantScope:
    return TenantScope(tenant_id=tenant_id, subject=SUBJECT)


def identity(
    *, source_id: str = "synthetic-source", engine: str = "postgresql", secret_ref: str = SECRET_ONE
) -> SourceIdentity:
    return SourceIdentity(source_id=source_id, engine=engine, secret_ref=secret_ref)


def test_create_is_tenant_owned_read_only_and_audited_without_secret_reference() -> None:
    store = MemorySourceStore()
    lifecycle = SourceLifecycle(repository=store, audit=store)

    created = run(lifecycle.create(scope=scope(), identity=identity()))

    assert created.tenant_id == TENANT_A
    assert created.identity.read_only is True
    assert created.identity.secret_ref == SECRET_ONE
    assert store.events == [
        SourceAuditEvent(
            tenant_id=TENANT_A,
            source_id="synthetic-source",
            actor_subject=SUBJECT,
            action=SourceAction.CREATED,
            revision=1,
        )
    ]
    assert SECRET_ONE not in repr(store.events)


def test_duplicate_create_and_cross_tenant_identifier_fail_closed() -> None:
    store = MemorySourceStore()
    lifecycle = SourceLifecycle(repository=store, audit=store)
    run(lifecycle.create(scope=scope(), identity=identity()))
    original_events = list(store.events)

    with pytest.raises(SourceAlreadyExists):
        run(lifecycle.create(scope=scope(), identity=identity()))

    with pytest.raises(SourceNotFound):
        run(lifecycle.update(scope=scope(TENANT_B), source_id="synthetic-source", identity=identity()))

    assert store.mutations == ["create"]
    assert store.events == original_events


def test_update_changes_metadata_but_cannot_rotate_reference_implicitly() -> None:
    store = MemorySourceStore()
    lifecycle = SourceLifecycle(repository=store, audit=store)
    run(lifecycle.create(scope=scope(), identity=identity()))

    changed = run(
        lifecycle.update(
            scope=scope(),
            source_id="synthetic-source",
            identity=identity(engine="sqlserver"),
        )
    )

    assert changed.identity.engine == "sqlserver"
    assert changed.identity.secret_ref == SECRET_ONE
    assert changed.revision == 2
    assert [event.action for event in store.events] == [SourceAction.CREATED, SourceAction.UPDATED]
    assert SECRET_ONE not in repr(store.events)

    with pytest.raises(SourceLifecycleError):
        run(
            lifecycle.update(
                scope=scope(),
                source_id="synthetic-source",
                identity=identity(engine="sqlserver", secret_ref=SECRET_TWO),
            )
        )
    assert store.configurations["synthetic-source"] == changed


@pytest.mark.parametrize("bad_reference", ["password=synthetic", "postgresql://user:pw@host/db"])
def test_secret_rotation_rejects_raw_secret_material(bad_reference: str) -> None:
    store = MemorySourceStore()
    lifecycle = SourceLifecycle(repository=store, audit=store)
    run(lifecycle.create(scope=scope(), identity=identity()))
    before = store.configurations["synthetic-source"]

    with pytest.raises(SourceLifecycleError):
        run(
            lifecycle.rotate_secret(
                scope=scope(), source_id="synthetic-source", secret_ref=bad_reference
            )
        )

    assert store.configurations["synthetic-source"] == before
    assert [event.action for event in store.events] == [SourceAction.CREATED]


def test_secret_rotation_updates_only_reference_and_audit_excludes_reference() -> None:
    store = MemorySourceStore()
    lifecycle = SourceLifecycle(repository=store, audit=store)
    run(lifecycle.create(scope=scope(), identity=identity()))

    rotated = run(
        lifecycle.rotate_secret(
            scope=scope(), source_id="synthetic-source", secret_ref=SECRET_TWO
        )
    )

    assert rotated.identity.secret_ref == SECRET_TWO
    assert rotated.identity.engine == "postgresql"
    assert rotated.revision == 2
    assert store.events[-1].action is SourceAction.SECRET_ROTATED
    assert SECRET_TWO not in repr(store.events)


def test_delete_removes_only_owned_source_and_appends_sanitized_audit_event() -> None:
    store = MemorySourceStore()
    lifecycle = SourceLifecycle(repository=store, audit=store)
    run(lifecycle.create(scope=scope(), identity=identity()))

    run(lifecycle.delete(scope=scope(), source_id="synthetic-source"))

    assert "synthetic-source" not in store.configurations
    assert store.events[-1].action is SourceAction.DELETED
    assert SECRET_ONE not in repr(store.events)


def test_connector_identity_rejects_non_reference_credentials() -> None:
    with pytest.raises(ValidationError):
        identity(secret_ref="postgresql://synthetic-user:synthetic-password@host/db")
