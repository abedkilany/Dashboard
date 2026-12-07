"""Synthetic security/lifecycle regression tests; authored only, NOT_RUN."""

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
    SourceRevisionConflict,
)
from dashboard_api.security.tenant_authorization import CredentialAction, TenantScope


TENANT_A = uuid4()
TENANT_B = uuid4()
SUBJECT = "synthetic-actor"
SECRET_ONE = "secret://synthetic/source-one"
SECRET_TWO = "secret://synthetic/source-two"


def run(coroutine):
    """Run async policy methods without requiring an unpinned pytest plugin."""
    return asyncio.run(coroutine)


class MemorySourceStore:
    """Synthetic CAS repository that models atomic configuration+audit writes."""

    def __init__(self) -> None:
        self.configurations: dict[tuple[UUID, str], SourceConfiguration] = {}
        self.events: list[SourceAuditEvent] = []
        self.mutations: list[str] = []
        self.fail_mutation = False
        self.mutation_failure: Exception | None = None
        self.lookup_failure: Exception | None = None

    async def get(self, *, tenant_id: UUID, source_id: str) -> SourceConfiguration | None:
        if self.lookup_failure is not None:
            raise self.lookup_failure
        return self.configurations.get((tenant_id, source_id))

    async def create_with_audit(
        self, *, configuration: SourceConfiguration, event: SourceAuditEvent
    ) -> bool:
        key = (configuration.tenant_id, configuration.identity.source_id)
        if key in self.configurations:
            return False
        if self.mutation_failure is not None:
            raise self.mutation_failure
        if self.fail_mutation:
            raise RuntimeError("synthetic repository failure")
        self.configurations[key] = configuration
        self.events.append(event)
        self.mutations.append("create")
        return True

    async def mutate_with_audit(
        self,
        *,
        tenant_id: UUID,
        source_id: str,
        expected_revision: int,
        replacement: SourceConfiguration | None,
        event: SourceAuditEvent,
    ) -> bool:
        key = (tenant_id, source_id)
        current = self.configurations.get(key)
        if current is None or current.revision != expected_revision:
            return False
        if self.mutation_failure is not None:
            raise self.mutation_failure
        if self.fail_mutation:
            raise RuntimeError("synthetic repository failure")
        if replacement is None:
            del self.configurations[key]
            self.mutations.append("delete")
        else:
            self.configurations[key] = replacement
            self.mutations.append("save")
        self.events.append(event)
        return True


class MemoryCredentialAuthorizer:
    """Test authorization decisions bound to tenant, source, reference and action."""

    def __init__(self, denied: set[tuple[UUID, str, str]] | None = None) -> None:
        self.denied = denied or set()
        self.calls: list[tuple[UUID, str, str, CredentialAction]] = []
        self.fail_closed = False

    async def is_authorized(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        secret_ref: str,
        action: CredentialAction,
    ) -> bool:
        key = (scope.tenant_id, source_id, secret_ref)
        self.calls.append((*key, action))
        if self.fail_closed:
            raise RuntimeError("synthetic authorization store unavailable")
        return key not in self.denied


def scope(tenant_id: UUID = TENANT_A) -> TenantScope:
    return TenantScope(tenant_id=tenant_id, subject=SUBJECT)


def identity(
    *, source_id: str = "synthetic-source", engine: str = "postgresql", secret_ref: str = SECRET_ONE
) -> SourceIdentity:
    return SourceIdentity(source_id=source_id, engine=engine, secret_ref=secret_ref)


def make_lifecycle(store=None, credentials=None):
    store = store or MemorySourceStore()
    credentials = credentials or MemoryCredentialAuthorizer()
    return store, credentials, SourceLifecycle(repository=store, credential_authorizer=credentials)


def test_create_is_tenant_owned_read_only_and_audited_without_secret_reference() -> None:
    store, credentials, lifecycle = make_lifecycle()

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
    assert credentials.calls[-1] == (TENANT_A, "synthetic-source", SECRET_ONE, CredentialAction.BIND)


def test_same_source_identifier_is_isolated_by_tenant_key() -> None:
    store, _, lifecycle = make_lifecycle()
    run(lifecycle.create(scope=scope(TENANT_A), identity=identity()))
    other = run(lifecycle.create(scope=scope(TENANT_B), identity=identity()))

    assert other.tenant_id == TENANT_B
    assert (TENANT_A, "synthetic-source") in store.configurations
    assert (TENANT_B, "synthetic-source") in store.configurations


def test_duplicate_create_fails_only_within_same_tenant() -> None:
    _, _, lifecycle = make_lifecycle()
    run(lifecycle.create(scope=scope(), identity=identity()))

    with pytest.raises(SourceAlreadyExists):
        run(lifecycle.create(scope=scope(), identity=identity()))


def test_foreign_credential_reference_denies_before_create_side_effects() -> None:
    store = MemorySourceStore()
    credentials = MemoryCredentialAuthorizer({(TENANT_A, "synthetic-source", SECRET_TWO)})
    _, _, lifecycle = make_lifecycle(store, credentials)

    with pytest.raises(SourceLifecycleError):
        run(lifecycle.create(scope=scope(), identity=identity(secret_ref=SECRET_TWO)))

    assert store.configurations == {}
    assert store.events == []
    assert store.mutations == []


def test_revoked_or_unavailable_credential_authorization_fails_closed() -> None:
    store = MemorySourceStore()
    credentials = MemoryCredentialAuthorizer()
    credentials.fail_closed = True
    _, _, lifecycle = make_lifecycle(store, credentials)

    with pytest.raises(SourceLifecycleError):
        run(lifecycle.create(scope=scope(), identity=identity()))

    assert store.configurations == {}
    assert store.events == []
    assert store.mutations == []


def test_cross_tenant_source_lookup_and_delete_fail_without_mutation() -> None:
    store, _, lifecycle = make_lifecycle()
    run(lifecycle.create(scope=scope(TENANT_A), identity=identity()))
    before_events = list(store.events)

    with pytest.raises(SourceNotFound):
        run(lifecycle.delete(scope=scope(TENANT_B), source_id="synthetic-source"))

    assert store.configurations[(TENANT_A, "synthetic-source")].tenant_id == TENANT_A
    assert store.events == before_events
    assert store.mutations == ["create"]


def test_update_is_tenant_qualified_revision_aware_and_keeps_credential() -> None:
    store, _, lifecycle = make_lifecycle()
    run(lifecycle.create(scope=scope(), identity=identity()))
    changed = run(
        lifecycle.update(
            scope=scope(), source_id="synthetic-source", identity=identity(engine="sqlserver")
        )
    )

    assert changed.identity.engine == "sqlserver"
    assert changed.identity.secret_ref == SECRET_ONE
    assert changed.revision == 2
    assert [event.action for event in store.events] == [SourceAction.CREATED, SourceAction.UPDATED]
    assert SECRET_ONE not in repr(store.events)
    with pytest.raises(SourceNotFound):
        run(lifecycle.update(scope=scope(TENANT_B), source_id="synthetic-source", identity=identity()))


def test_secret_rotation_authorizes_new_reference_before_atomic_mutation() -> None:
    store = MemorySourceStore()
    credentials = MemoryCredentialAuthorizer({(TENANT_A, "synthetic-source", SECRET_TWO)})
    _, _, lifecycle = make_lifecycle(store, credentials)
    run(lifecycle.create(scope=scope(), identity=identity()))
    before_events = list(store.events)

    with pytest.raises(SourceLifecycleError):
        run(lifecycle.rotate_secret(scope=scope(), source_id="synthetic-source", secret_ref=SECRET_TWO))

    assert store.configurations[(TENANT_A, "synthetic-source")].identity.secret_ref == SECRET_ONE
    assert store.events == before_events
    assert store.mutations == ["create"]


def test_secret_rotation_updates_only_reference_and_audit_excludes_reference() -> None:
    store, credentials, lifecycle = make_lifecycle()
    run(lifecycle.create(scope=scope(), identity=identity()))
    rotated = run(
        lifecycle.rotate_secret(scope=scope(), source_id="synthetic-source", secret_ref=SECRET_TWO)
    )

    assert rotated.identity.secret_ref == SECRET_TWO
    assert rotated.identity.engine == "postgresql"
    assert rotated.revision == 2
    assert store.events[-1].action is SourceAction.SECRET_ROTATED
    assert SECRET_TWO not in repr(store.events)
    assert credentials.calls[-1] == (TENANT_A, "synthetic-source", SECRET_TWO, CredentialAction.BIND)


def test_stale_revision_conflict_does_not_append_audit_event() -> None:
    class StaleReadStore(MemorySourceStore):
        stale_snapshot: SourceConfiguration | None = None

        async def get(self, *, tenant_id: UUID, source_id: str) -> SourceConfiguration | None:
            if self.stale_snapshot is not None:
                snapshot, self.stale_snapshot = self.stale_snapshot, None
                return snapshot
            return await super().get(tenant_id=tenant_id, source_id=source_id)

    store = StaleReadStore()
    _, _, lifecycle = make_lifecycle(store)
    created = run(lifecycle.create(scope=scope(), identity=identity()))
    stored = store.configurations[(TENANT_A, "synthetic-source")]
    store.configurations[(TENANT_A, "synthetic-source")] = SourceConfiguration(
        tenant_id=TENANT_A, identity=stored.identity, revision=created.revision + 1
    )
    store.stale_snapshot = created
    event_count = len(store.events)

    with pytest.raises(SourceRevisionConflict):
        run(lifecycle.update(scope=scope(), source_id="synthetic-source", identity=identity(engine="sqlserver")))

    assert len(store.events) == event_count
    assert store.mutations == ["create"]


def test_repository_failure_keeps_audit_and_configuration_unchanged() -> None:
    store, _, lifecycle = make_lifecycle()
    store.fail_mutation = True

    with pytest.raises(SourceLifecycleError):
        run(lifecycle.create(scope=scope(), identity=identity()))

    assert store.configurations == {}
    assert store.events == []


def test_repository_diagnostic_is_not_exposed_through_lifecycle_error_chain() -> None:
    store = MemorySourceStore()
    diagnostic = "synthetic-password=do-not-log"
    store.mutation_failure = RuntimeError(diagnostic)
    _, _, lifecycle = make_lifecycle(store)

    with pytest.raises(SourceLifecycleError) as failure:
        run(lifecycle.create(scope=scope(), identity=identity()))

    assert str(failure.value) == "source mutation failed"
    assert failure.value.__cause__ is None
    assert failure.value.__suppress_context__ is True
    assert diagnostic not in repr(failure.value)
    assert store.configurations == {}
    assert store.events == []


def test_lookup_diagnostic_is_not_exposed_through_lifecycle_error_chain() -> None:
    store = MemorySourceStore()
    diagnostic = "synthetic://user:password@private-host"
    store.lookup_failure = RuntimeError(diagnostic)
    _, _, lifecycle = make_lifecycle(store)

    with pytest.raises(SourceLifecycleError) as failure:
        run(lifecycle.delete(scope=scope(), source_id="synthetic-source"))

    assert str(failure.value) == "source lookup failed"
    assert failure.value.__cause__ is None
    assert failure.value.__suppress_context__ is True
    assert diagnostic not in repr(failure.value)
    assert store.events == []


def test_delete_is_tenant_qualified_and_audited_atomically() -> None:
    store, _, lifecycle = make_lifecycle()
    run(lifecycle.create(scope=scope(), identity=identity()))
    run(lifecycle.delete(scope=scope(), source_id="synthetic-source"))

    assert (TENANT_A, "synthetic-source") not in store.configurations
    assert store.events[-1].action is SourceAction.DELETED
    assert store.events[-1].revision == 1
    assert SECRET_ONE not in repr(store.events)


@pytest.mark.parametrize("bad_reference", ["password=synthetic", "postgresql://user:pw@host/db"])
def test_secret_rotation_rejects_raw_secret_material(bad_reference: str) -> None:
    store, _, lifecycle = make_lifecycle()
    run(lifecycle.create(scope=scope(), identity=identity()))
    before = store.configurations[(TENANT_A, "synthetic-source")]

    with pytest.raises(SourceLifecycleError):
        run(lifecycle.rotate_secret(scope=scope(), source_id="synthetic-source", secret_ref=bad_reference))

    assert store.configurations[(TENANT_A, "synthetic-source")] == before
    assert [event.action for event in store.events] == [SourceAction.CREATED]


def test_connector_identity_rejects_non_reference_credentials() -> None:
    with pytest.raises(ValidationError):
        identity(secret_ref="postgresql://synthetic-user:synthetic-password@host/db")
