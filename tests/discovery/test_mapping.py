"""Synthetic mapping policy regressions; authored only, NOT_RUN."""

import asyncio
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from dashboard_api.discovery.mapping import (
    CatalogFieldBinding,
    MappingAction,
    MappingCreateReceipt,
    MappingCreateReservation,
    CreateReservationState,
    MappingErrorCode,
    MappingMethod,
    MappingService,
    MappingServiceError,
    MappingSnapshot,
    MappingState,
    SuggestionCandidate,
    SuggestionAuthorization,
    SuggestionResponse,
    SuggestionMetadata,
    _suggestion_envelope_size,
    _suggestion_input_fingerprint,
)
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_A = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
TENANT_B = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
SUBJECT = "synthetic-actor-a"
SOURCE_ID = "synthetic-source-a"
SOURCE_REVISION = 7
OBJECT_ID = "cat2_" + "a" * 64
FIELD_ID = "fld1_" + "b" * 64
FINGERPRINT = "fp2_" + "c" * 64
TARGET_A = "synthetic.metric.balance"
TARGET_B = "synthetic.metric.revenue"
REQUEST_ID = "synthetic-request-1"
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def run(coroutine):
    return asyncio.run(coroutine)


def scope(tenant_id=TENANT_A):
    return TenantScope(tenant_id=tenant_id, subject=SUBJECT)


class FakeCatalog:
    def __init__(self):
        self.binding = CatalogFieldBinding(
            tenant_id=TENANT_A,
            source_id=SOURCE_ID,
            source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID,
            field_id=FIELD_ID,
            schema_fingerprint=FINGERPRINT,
            schema_name="synthetic_schema",
            object_name="accounts",
            object_type="table",
            field_name="balance",
            native_type="decimal",
            nullable=True,
        )
        self.calls = []

    async def resolve_field(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs["source_id"] != SOURCE_ID or kwargs["source_revision"] != SOURCE_REVISION:
            return None
        return self.binding


class FakeTargets:
    def __init__(self, allowed=None):
        self.allowed = set({TARGET_A, TARGET_B} if allowed is None else allowed)
        self.calls = []

    async def is_target_authorized(self, *, scope, target_id):
        self.calls.append((scope.tenant_id, scope.subject, target_id))
        return target_id in self.allowed


class FakeProvider:
    def __init__(self, response=None, failure=False):
        self.response = response or SuggestionResponse(
            provider_id="synthetic-provider",
            model_id="synthetic-model-v1",
            template_version="template-v1",
            candidates=(
                SuggestionCandidate(target_id=TARGET_A, suggestion_id="suggestion-a"),
                SuggestionCandidate(target_id=TARGET_B, suggestion_id="suggestion-b"),
            ),
        )
        self.failure = failure
        self.requests = []
        self.timeline = []

    async def suggest(self, request):
        self.timeline.append("provider")
        self.requests.append(request)
        if self.failure:
            raise RuntimeError("synthetic provider diagnostic must not escape")
        return self.response


class FakeDecisionAuthorizer:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []
        self.order = []

    async def is_authorized(self, **kwargs):
        self.calls.append(kwargs)
        self.order.append("authorize")
        return self.allowed


class FakeSuggestionAuthorizer:
    def __init__(self, allowed=True, metadata_export_approved=True,
                 mismatched_fingerprint=False, mismatched_destination=False):
        self.allowed = allowed
        self.metadata_export_approved = metadata_export_approved
        self.mismatched_fingerprint = mismatched_fingerprint
        self.mismatched_destination = mismatched_destination
        self.calls = []
        self.order = []

    async def is_authorized(self, **kwargs):
        self.calls.append(kwargs)
        self.order.append("authorize_suggest")
        return SuggestionAuthorization(
            allowed=self.allowed,
            approved_purpose=kwargs["purpose"] if self.metadata_export_approved else None,
            approved_destination_id=(
                "synthetic-wrong-destination" if self.mismatched_destination
                else kwargs["destination_id"] if self.metadata_export_approved else None
            ),
            approved_metadata_fingerprint=(
                "sfp1_" + "0" * 64 if self.mismatched_fingerprint
                else kwargs["metadata_fingerprint"] if self.metadata_export_approved else None
            ),
        )


class MemoryMappingRepository:
    """Synthetic tenant-keyed CAS store modeling atomic audit append behavior."""

    def __init__(self):
        self.rows = {}
        self.states = {}
        self.decisions = []
        self.events = []
        self.receipts = {}
        self.reservations = {}
        self.fenced_reservations = {}
        self.order = []
        self.fail_mutation = False
        self.force_conflict = False

    async def get_latest(self, *, tenant_id, mapping_id):
        key = (tenant_id, mapping_id)
        revision = self.rows.get(key, [])
        if not revision:
            return None
        current = revision[-1]
        latest_decision = next(
            (decision for decision in reversed(self.decisions)
             if decision.mapping_id == mapping_id
             and decision.tenant_id == tenant_id
             and decision.revision == current.revision),
            None,
        )
        return MappingSnapshot(
            revision=current,
            state=self.states[key],
            latest_decision=latest_decision,
        )

    async def list_latest(self, *, tenant_id, limit):
        rows = [
            MappingSnapshot(self.rows[key][-1], self.states[key])
            for key in self.rows
            if key[0] == tenant_id
        ]
        return tuple(sorted(rows, key=lambda row: row.revision.mapping_id)[:limit])

    async def get_history(self, *, tenant_id, mapping_id):
        rows = self.rows.get((tenant_id, mapping_id))
        return tuple(rows) if rows is not None else None

    async def reserve_create_request(
        self, *, tenant_id, source_id, request_id, request_fingerprint, lease_seconds
    ):
        key = (tenant_id, source_id, request_id)
        receipt = self.receipts.get(key)
        if receipt is not None:
            state = (CreateReservationState.COMPLETED
                     if receipt.request_fingerprint == request_fingerprint
                     else CreateReservationState.CONFLICT)
            return MappingCreateReservation(
                state, tenant_id, source_id, request_id, request_fingerprint, receipt=receipt
            )
        held = self.reservations.get(key)
        if held is not None:
            state = (CreateReservationState.FENCED
                     if held.state is CreateReservationState.FENCED
                     else CreateReservationState.IN_PROGRESS
                     if held.request_fingerprint == request_fingerprint
                     else CreateReservationState.CONFLICT)
            return MappingCreateReservation(
                state, tenant_id, source_id, request_id, request_fingerprint
            )
        token = str(uuid4())
        self.reservations[key] = MappingCreateReservation(
            CreateReservationState.ACQUIRED, tenant_id, source_id, request_id,
            request_fingerprint, reservation_token=token,
            lease_expires_at=NOW + timedelta(seconds=lease_seconds),
        )
        return self.reservations[key]

    async def release_create_reservation(self, *, reservation):
        key = (reservation.tenant_id, reservation.source_id, reservation.request_id)
        if self.reservations.get(key) == reservation:
            self.reservations.pop(key, None)

    async def fence_create_reservation(self, *, reservation, reason_code):
        key = (reservation.tenant_id, reservation.source_id, reservation.request_id)
        if self.reservations.get(key) == reservation:
            fenced = replace(reservation, state=CreateReservationState.FENCED)
            self.reservations[key] = fenced
            self.fenced_reservations[key] = reason_code

    async def create_many_with_audit(
        self, *, revisions, events, reservation
    ):
        self.order.append("create")
        if self.fail_mutation:
            return None
        if revisions and len(revisions) != len(events):
            return None
        if not revisions and len(events) != 1:
            return None
        first = revisions[0] if revisions else None
        if first is None:
            event = events[0]
            receipt_key = (event.tenant_id, event.source_id, reservation.request_id)
            tenant_id, source_id = event.tenant_id, event.source_id
        else:
            receipt_key = (first.tenant_id, first.source_id, reservation.request_id)
            tenant_id, source_id = first.tenant_id, first.source_id
        previous = self.receipts.get(receipt_key)
        if previous is not None:
            if previous.request_fingerprint == reservation.request_fingerprint:
                return previous.revisions
            return None
        held = self.reservations.get(receipt_key)
        if held != reservation or reservation.state is not CreateReservationState.ACQUIRED:
            return None
        keys = [(row.tenant_id, row.mapping_id) for row in revisions]
        if len(keys) != len(set(keys)) or any(key in self.rows for key in keys):
            return None
        if revisions:
            for row, event in zip(revisions, events, strict=True):
                self.rows[(row.tenant_id, row.mapping_id)] = [row]
                self.states[(row.tenant_id, row.mapping_id)] = row.initial_state
                self.events.append(event)
        self.events.extend(events[len(revisions):])
        self.receipts[receipt_key] = MappingCreateReceipt(
            tenant_id=tenant_id,
            source_id=source_id,
            request_id=reservation.request_id,
            request_fingerprint=reservation.request_fingerprint,
            revisions=tuple(revisions),
        )
        self.reservations.pop(receipt_key, None)
        return tuple(revisions)

    async def create_child_with_audit(
        self, *, tenant_id, mapping_id, expected_revision, revision, events
    ):
        self.order.append("revise")
        key = (tenant_id, mapping_id)
        rows = self.rows.get(key, [])
        if (
            self.fail_mutation or self.force_conflict or not rows
            or rows[-1].revision != expected_revision or len(events) != 2
        ):
            return False
        if revision.revision != expected_revision + 1 or revision.parent_revision != expected_revision:
            return False
        rows.append(revision)
        self.states[key] = revision.initial_state
        self.events.extend(events)
        return True

    async def decide_with_audit(
        self, *, tenant_id, mapping_id, expected_revision, expected_state,
        expected_token, decision, event
    ):
        self.order.append("decide")
        key = (tenant_id, mapping_id)
        rows = self.rows.get(key, [])
        if (
            self.fail_mutation or self.force_conflict or not rows
            or rows[-1].revision != expected_revision
            or self.states[key] != expected_state
            or decision.revision != expected_revision
            or decision.expected_token != expected_token
        ):
            return False
        prior = next(
            (row for row in reversed(self.decisions)
             if row.mapping_id == mapping_id and row.tenant_id == tenant_id
             and row.revision == rows[-1].revision),
            None,
        )
        if MappingSnapshot(rows[-1], self.states[key], prior).decision_token != expected_token:
            return False
        self.states[key] = decision.resulting_state
        self.decisions.append(decision)
        self.events.append(event)
        return True

    async def append_authorization_denial(self, *, tenant_id, event):
        if event.tenant_id == tenant_id:
            self.events.append(event)


def make_service(
    *, provider=None, authorizer=None, suggestion_authorizer=None,
    targets=None, catalog=None, repository=None, suggestion_timeout_seconds=30,
    suggestion_cancel_grace_seconds=2,
):
    catalog = catalog or FakeCatalog()
    targets = targets or FakeTargets()
    repository = repository or MemoryMappingRepository()
    authorizer = authorizer or FakeDecisionAuthorizer()
    service = MappingService(
        catalog=catalog,
        targets=targets,
        repository=repository,
        decision_authorizer=authorizer,
        suggestion_provider=provider,
        suggestion_authorizer=suggestion_authorizer,
        suggestion_destination_id="synthetic-provider-destination" if provider is not None else None,
        suggestion_timeout_seconds=suggestion_timeout_seconds,
        suggestion_cancel_grace_seconds=suggestion_cancel_grace_seconds,
        now=lambda: NOW,
    )
    return service, catalog, targets, repository, authorizer


def create_manual(service, **overrides):
    values = {
        "scope": scope(),
        "source_id": SOURCE_ID,
        "source_revision": SOURCE_REVISION,
        "object_id": OBJECT_ID,
        "field_id": FIELD_ID,
        "schema_fingerprint": FINGERPRINT,
        "target_id": TARGET_A,
        "request_id": REQUEST_ID,
    }
    values.update(overrides)
    return run(service.create_manual_draft(**values))


def decide(service, revision, *, action, reason_code=None, token=None):
    snapshot = run(service.get(scope=scope(), mapping_id=revision.mapping_id))
    return run(service.decide(
        scope=scope(),
        mapping_id=revision.mapping_id,
        expected_revision=revision.revision,
        expected_decision_token=token or snapshot.decision_token,
        action=action,
        request_id=REQUEST_ID,
        reason_code=reason_code,
    ))


def test_manual_mapping_starts_as_inactive_tenant_bound_draft_with_atomic_audit():
    service, catalog, _, repository, _ = make_service()

    draft = create_manual(service)
    snapshot = run(service.get(scope=scope(), mapping_id=draft.mapping_id))

    assert draft.initial_state is MappingState.DRAFT
    assert draft.method is MappingMethod.MANUAL
    assert draft.tenant_id == TENANT_A
    assert draft.source_revision == SOURCE_REVISION
    assert draft.object_id == OBJECT_ID and draft.field_id == FIELD_ID
    assert draft.schema_fingerprint == FINGERPRINT
    assert snapshot.state is MappingState.DRAFT
    assert not repository.decisions
    assert len(repository.events) == 1
    assert repository.events[0].source_revision == SOURCE_REVISION
    assert repository.events[0].target_id == TARGET_A
    assert catalog.calls[0]["scope"] == scope()


def test_manual_create_retry_is_idempotent_and_reused_request_id_conflicts_on_change():
    service, _, _, repository, _ = make_service()
    first = create_manual(service)
    event_count = len(repository.events)
    retry = create_manual(service)

    assert retry == first
    assert len(repository.rows[(TENANT_A, first.mapping_id)]) == 1
    assert len(repository.events) == event_count

    with pytest.raises(MappingServiceError) as conflict:
        create_manual(service, target_id=TARGET_B)
    assert conflict.value.code is MappingErrorCode.CONFLICT
    assert len(repository.rows) == 1
    assert len(repository.events) == event_count


def test_concurrent_identical_suggestion_request_dispatches_provider_once():
    class BlockingProvider(FakeProvider):
        def __init__(self):
            super().__init__()
            self.started = asyncio.Event()
            self.release = asyncio.Event()

        async def suggest(self, request):
            self.requests.append(request)
            self.timeline.append("provider")
            self.started.set()
            await asyncio.wait_for(self.release.wait(), timeout=5)
            return self.response

    provider = BlockingProvider()
    service, _, _, _, _ = make_service(
        provider=provider, suggestion_authorizer=FakeSuggestionAuthorizer()
    )

    async def scenario():
        first = asyncio.create_task(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
        try:
            await asyncio.wait_for(provider.started.wait(), timeout=5)
            with pytest.raises(MappingServiceError) as duplicate:
                await asyncio.wait_for(
                    service.create_suggestion_drafts(
                        scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
                        object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
                        request_id=REQUEST_ID,
                    ),
                    timeout=5,
                )
            assert duplicate.value.code is MappingErrorCode.CONFLICT
            provider.release.set()
            return await asyncio.wait_for(first, timeout=5)
        finally:
            provider.release.set()
            if not first.done():
                first.cancel()
            await asyncio.gather(first, return_exceptions=True)

    result = run(scenario())
    assert len(result) == 2
    assert len(provider.requests) == 1


def test_malformed_repository_snapshot_fails_closed():
    service, _, _, repository, _ = make_service()
    revision = create_manual(service)
    key = (TENANT_A, revision.mapping_id)
    repository.states[key] = "approved"
    with pytest.raises(MappingServiceError) as failure:
        run(service.get(scope=scope(), mapping_id=revision.mapping_id))
    assert failure.value.code is MappingErrorCode.PERSISTENCE_FAILED


def test_repository_cannot_return_terminal_initial_state_without_decision():
    service, _, _, repository, _ = make_service()
    revision = create_manual(service)
    key = (TENANT_A, revision.mapping_id)
    repository.rows[key][-1] = replace(revision, initial_state=MappingState.APPROVED)
    repository.states[key] = MappingState.APPROVED
    with pytest.raises(MappingServiceError) as failure:
        run(service.get(scope=scope(), mapping_id=revision.mapping_id))
    assert failure.value.code is MappingErrorCode.PERSISTENCE_FAILED


def test_repository_cannot_return_method_state_mismatch():
    service, _, _, repository, _ = make_service()
    revision = create_manual(service)
    key = (TENANT_A, revision.mapping_id)
    repository.rows[key][-1] = replace(revision, method=MappingMethod.AI_SUGGESTED)
    with pytest.raises(MappingServiceError) as failure:
        run(service.get(scope=scope(), mapping_id=revision.mapping_id))
    assert failure.value.code is MappingErrorCode.PERSISTENCE_FAILED


def test_suggestion_metadata_envelope_enforces_field_and_byte_bound():
    metadata = SuggestionMetadata(
        schema_name="s" * 256, object_name="o" * 256, object_type="table",
        field_name="f" * 256, native_type="n" * 256, nullable=True,
        schema_fingerprint=FINGERPRINT,
    )
    size = _suggestion_envelope_size(
        metadata, destination_id="synthetic-provider-destination",
        purpose="mapping.suggestion.draft.v1", idempotency_key=REQUEST_ID,
    )
    assert size <= 8192
    with pytest.raises(ValueError):
        _suggestion_envelope_size(
            replace(metadata, field_name="f" * 257),
            destination_id="synthetic-provider-destination",
            purpose="mapping.suggestion.draft.v1", idempotency_key=REQUEST_ID,
        )


def test_create_rejects_repository_revision_that_changes_bound_target():
    class MalformingRepository(MemoryMappingRepository):
        async def create_many_with_audit(self, *, revisions, events, reservation):
            created = await super().create_many_with_audit(
                revisions=revisions, events=events, reservation=reservation
            )
            if created:
                return (replace(created[0], target_id=TARGET_B), *created[1:])
            return created

    service, _, _, _, _ = make_service(repository=MalformingRepository())
    with pytest.raises(MappingServiceError) as failure:
        create_manual(service)
    assert failure.value.code is MappingErrorCode.CONFLICT


def test_create_rejects_repository_revision_with_wrong_creator():
    class MalformingRepository(MemoryMappingRepository):
        async def create_many_with_audit(self, *, revisions, events, reservation):
            created = await super().create_many_with_audit(
                revisions=revisions, events=events, reservation=reservation
            )
            if created:
                return (replace(created[0], created_by="synthetic-other-actor"), *created[1:])
            return created

    service, _, _, _, _ = make_service(repository=MalformingRepository())
    with pytest.raises(MappingServiceError) as failure:
        create_manual(service)
    assert failure.value.code is MappingErrorCode.CONFLICT


def test_suggestion_create_validates_full_provenance_returned_by_repository():
    class MalformingRepository(MemoryMappingRepository):
        async def create_many_with_audit(self, *, revisions, events, reservation):
            created = await super().create_many_with_audit(
                revisions=revisions, events=events, reservation=reservation
            )
            if created:
                return (replace(
                    created[0], template_version="wrong-template",
                    input_fingerprint="sfp1_" + "0" * 64,
                ), *created[1:])
            return created

    provider = FakeProvider()
    service, _, _, repository, _ = make_service(
        provider=provider,
        suggestion_authorizer=FakeSuggestionAuthorizer(),
        repository=MalformingRepository(),
    )
    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert failure.value.code is MappingErrorCode.CONFLICT
    assert not repository.reservations


def test_completed_create_receipt_is_checked_against_request_fingerprint():
    service, _, _, repository, _ = make_service()
    created = create_manual(service)
    key = (TENANT_A, SOURCE_ID, REQUEST_ID)
    receipt = repository.receipts[key]
    repository.receipts[key] = replace(receipt, request_fingerprint="mcr1_" + "0" * 64)
    with pytest.raises(MappingServiceError) as failure:
        create_manual(service)
    assert failure.value.code is MappingErrorCode.CONFLICT
    assert repository.rows[(TENANT_A, created.mapping_id)] == [created]


def test_malformed_create_lease_fails_closed():
    for expiry in (
        datetime(2099, 1, 1),
        NOW + timedelta(seconds=301),
        NOW - timedelta(seconds=1),
    ):
        class MalformedLeaseRepository(MemoryMappingRepository):
            async def reserve_create_request(self, **kwargs):
                reservation = await super().reserve_create_request(**kwargs)
                malformed = replace(reservation, lease_expires_at=expiry)
                key = (malformed.tenant_id, malformed.source_id, malformed.request_id)
                self.reservations[key] = malformed
                return malformed

        service, _, _, repository, _ = make_service(repository=MalformedLeaseRepository())
        with pytest.raises(MappingServiceError) as failure:
            create_manual(service)
        assert failure.value.code is MappingErrorCode.PERSISTENCE_FAILED
        assert not repository.reservations



def test_suggestions_use_only_minimized_metadata_and_remain_untrusted_drafts():
    provider = FakeProvider()
    suggest_auth = FakeSuggestionAuthorizer()
    provider.timeline = suggest_auth.order
    service, catalog, _, repository, _ = make_service(
        provider=provider, suggestion_authorizer=suggest_auth
    )

    suggested = run(service.create_suggestion_drafts(
        scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
        object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
        request_id=REQUEST_ID,
    ))

    assert len(suggested) == 2
    assert all(row.initial_state is MappingState.SUGGESTED for row in suggested)
    assert all(row.method is MappingMethod.AI_SUGGESTED for row in suggested)
    assert all(row.provider_id == "synthetic-provider" for row in suggested)
    assert all(row.input_fingerprint.startswith("sfp1_") for row in suggested)
    assert not repository.decisions
    metadata = provider.requests[0].metadata
    assert metadata == SuggestionMetadata(
        schema_name=catalog.binding.schema_name,
        object_name=catalog.binding.object_name,
        object_type=catalog.binding.object_type,
        field_name=catalog.binding.field_name,
        native_type=catalog.binding.native_type,
        nullable=catalog.binding.nullable,
        schema_fingerprint=catalog.binding.schema_fingerprint,
    )
    assert metadata.schema_name == "synthetic_schema"
    assert metadata.object_name == "accounts" and metadata.object_type == "table"
    assert metadata.field_name == "balance" and metadata.native_type == "decimal"
    assert not hasattr(metadata, "rows")
    assert not hasattr(metadata, "secret_ref")
    assert not hasattr(metadata, "connection_string")
    assert suggest_auth.calls == [{
        "scope": scope(), "source_id": SOURCE_ID,
        "source_revision": SOURCE_REVISION, "object_id": OBJECT_ID,
        "field_id": FIELD_ID,
        "purpose": "mapping.suggestion.draft.v1",
        "destination_id": "synthetic-provider-destination",
        "metadata_fingerprint": _suggestion_input_fingerprint(metadata),
    }]
    assert suggest_auth.order == ["authorize_suggest", "provider"]
    assert provider.requests[0].purpose == "mapping.suggestion.draft.v1"
    assert provider.requests[0].destination_id == "synthetic-provider-destination"
    retry = run(service.create_suggestion_drafts(
        scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
        object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
        request_id=REQUEST_ID,
    ))
    assert retry == suggested
    assert len(provider.requests) == 1
    assert len(repository.events) == len(suggested)


def test_missing_or_denied_suggest_action_never_dispatches_provider():
    provider = FakeProvider()
    denied = FakeSuggestionAuthorizer(allowed=False)
    service, _, _, repository, _ = make_service(
        provider=provider, suggestion_authorizer=denied
    )

    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))

    assert failure.value.code is MappingErrorCode.DENIED
    assert denied.calls and not provider.requests
    assert not repository.rows

    no_authorizer_service, _, _, no_auth_repo, _ = make_service(provider=provider)
    with pytest.raises(MappingServiceError) as missing:
        run(no_authorizer_service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert missing.value.code is MappingErrorCode.DENIED
    assert not provider.requests and not no_auth_repo.rows
    assert no_auth_repo.events[-1].action == "mapping.suggest"
    assert no_auth_repo.events[-1].outcome == "denied"
    assert no_auth_repo.events[-1].reason_code == "authorizer_unavailable"

    export_denied = FakeSuggestionAuthorizer(metadata_export_approved=False)
    export_service, _, _, export_repo, _ = make_service(
        provider=provider, suggestion_authorizer=export_denied
    )
    with pytest.raises(MappingServiceError) as unclassified:
        run(export_service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert unclassified.value.code is MappingErrorCode.DENIED
    assert not provider.requests and not export_repo.rows
    assert export_repo.events[-1].reason_code == "metadata_export_not_approved"

    mismatched = FakeSuggestionAuthorizer(mismatched_fingerprint=True)
    mismatch_service, _, _, mismatch_repo, _ = make_service(
        provider=provider, suggestion_authorizer=mismatched
    )
    with pytest.raises(MappingServiceError) as mismatch:
        run(mismatch_service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert mismatch.value.code is MappingErrorCode.DENIED
    assert not provider.requests and mismatch_repo.events[-1].reason_code == "metadata_export_not_approved"

    wrong_destination = FakeSuggestionAuthorizer(mismatched_destination=True)
    destination_service, _, _, destination_repo, _ = make_service(
        provider=provider, suggestion_authorizer=wrong_destination
    )
    with pytest.raises(MappingServiceError) as destination_failure:
        run(destination_service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert destination_failure.value.code is MappingErrorCode.DENIED
    assert not provider.requests
    assert destination_repo.events[-1].reason_code == "metadata_export_not_approved"


def test_suggestion_rejects_non_catalog_object_type_before_authorization_or_dispatch():
    catalog = FakeCatalog()
    catalog.binding = replace(catalog.binding, object_type="unsupported")
    provider = FakeProvider()
    authorizer = FakeSuggestionAuthorizer()
    service, _, _, repository, _ = make_service(
        provider=provider, suggestion_authorizer=authorizer, catalog=catalog
    )
    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert failure.value.code is MappingErrorCode.INVALID
    assert not authorizer.calls and not provider.requests and not repository.rows
    assert repository.events[-1].outcome == "denied"
    assert repository.events[-1].reason_code == "catalog_metadata_invalid"


def test_suggestion_denial_fails_closed_when_required_audit_cannot_be_written():
    class BrokenDenialAuditRepository(MemoryMappingRepository):
        async def append_authorization_denial(self, *, tenant_id, event):
            raise RuntimeError("synthetic audit store unavailable")

    provider = FakeProvider()
    service, _, _, repository, _ = make_service(
        provider=provider,
        suggestion_authorizer=FakeSuggestionAuthorizer(allowed=False),
        repository=BrokenDenialAuditRepository(),
    )
    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert failure.value.code is MappingErrorCode.PERSISTENCE_FAILED
    assert not provider.requests and not repository.rows and not repository.events


def test_suggestion_provider_failure_is_sanitized_and_persists_nothing():
    provider = FakeProvider(failure=True)
    service, _, _, repository, _ = make_service(
        provider=provider, suggestion_authorizer=FakeSuggestionAuthorizer()
    )

    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))

    assert failure.value.code is MappingErrorCode.PROVIDER_FAILED
    assert "synthetic provider diagnostic" not in str(failure.value)
    assert not repository.rows and not repository.events
    assert not repository.reservations


def test_suggestion_timeout_cancels_provider_and_releases_owned_reservation():
    class SlowProvider(FakeProvider):
        def __init__(self):
            super().__init__()
            self.started = asyncio.Event()
            self.never = asyncio.Event()
            self.cancelled = False

        async def suggest(self, request):
            self.requests.append(request)
            self.started.set()
            try:
                await self.never.wait()
            finally:
                self.cancelled = True

    provider = SlowProvider()
    service, _, _, repository, _ = make_service(
        provider=provider,
        suggestion_authorizer=FakeSuggestionAuthorizer(),
        suggestion_timeout_seconds=0.01,
    )
    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert failure.value.code is MappingErrorCode.PROVIDER_FAILED
    assert provider.cancelled
    assert not repository.reservations and not repository.rows and not repository.events


def test_caller_cancellation_cancels_provider_and_releases_owned_reservation():
    class SlowProvider(FakeProvider):
        def __init__(self):
            super().__init__()
            self.started = asyncio.Event()
            self.never = asyncio.Event()
            self.cancelled = False

        async def suggest(self, request):
            self.requests.append(request)
            self.started.set()
            try:
                await self.never.wait()
            finally:
                self.cancelled = True

    provider = SlowProvider()
    service, _, _, repository, _ = make_service(
        provider=provider, suggestion_authorizer=FakeSuggestionAuthorizer()
    )

    async def scenario():
        task = asyncio.create_task(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
        await provider.started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    run(scenario())
    assert provider.cancelled
    assert not repository.reservations and not repository.rows and not repository.events


def test_provider_that_ignores_cancel_is_fenced_and_retry_cannot_overlap():
    class SlowCancelProvider(FakeProvider):
        def __init__(self):
            super().__init__()
            self.started = asyncio.Event()
            self.release = asyncio.Event()
            self.never = asyncio.Event()
            self.stopped = asyncio.Event()

        async def suggest(self, request):
            self.requests.append(request)
            self.started.set()
            try:
                await self.never.wait()
            except asyncio.CancelledError:
                await self.release.wait()
                self.stopped.set()
                return self.response

    provider = SlowCancelProvider()
    service, _, _, repository, _ = make_service(
        provider=provider,
        suggestion_authorizer=FakeSuggestionAuthorizer(),
        suggestion_timeout_seconds=0.01,
        suggestion_cancel_grace_seconds=0.01,
    )

    async def scenario():
        with pytest.raises(MappingServiceError) as failure:
            await service.create_suggestion_drafts(
                scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
                object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
                request_id=REQUEST_ID,
            )
        assert failure.value.code is MappingErrorCode.PROVIDER_FAILED
        key = (TENANT_A, SOURCE_ID, REQUEST_ID)
        assert repository.reservations[key].state is CreateReservationState.FENCED
        with pytest.raises(MappingServiceError) as duplicate:
            await service.create_suggestion_drafts(
                scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
                object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
                request_id=REQUEST_ID,
            )
        assert duplicate.value.code is MappingErrorCode.CONFLICT
        assert len(provider.requests) == 1
        provider.release.set()
        await provider.stopped.wait()

    run(scenario())
    assert not repository.rows and not repository.events


def test_cancellation_during_target_authorization_releases_reservation():
    class BlockingTargets(FakeTargets):
        def __init__(self):
            super().__init__()
            self.started = asyncio.Event()
            self.never = asyncio.Event()

        async def is_target_authorized(self, *, scope, target_id):
            self.started.set()
            await self.never.wait()
            return await super().is_target_authorized(scope=scope, target_id=target_id)

    provider = FakeProvider()
    targets = BlockingTargets()
    service, _, _, repository, _ = make_service(
        provider=provider, targets=targets,
        suggestion_authorizer=FakeSuggestionAuthorizer(),
    )

    async def scenario():
        task = asyncio.create_task(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
        await targets.started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    run(scenario())
    assert len(provider.requests) == 1
    assert not repository.reservations and not repository.rows and not repository.events


def test_cancellation_while_create_reservation_is_acquired_releases_owner_and_skips_provider():
    class BlockingReservationRepository(MemoryMappingRepository):
        def __init__(self):
            super().__init__()
            self.acquired = asyncio.Event()
            self.return_reservation = asyncio.Event()

        async def reserve_create_request(self, **kwargs):
            reservation = await super().reserve_create_request(**kwargs)
            self.acquired.set()
            await self.return_reservation.wait()
            return reservation

    provider = FakeProvider()
    repository = BlockingReservationRepository()
    service, _, _, _, _ = make_service(
        provider=provider,
        suggestion_authorizer=FakeSuggestionAuthorizer(),
        repository=repository,
    )

    async def scenario():
        task = asyncio.create_task(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
        await repository.acquired.wait()
        key = (TENANT_A, SOURCE_ID, REQUEST_ID)
        assert repository.reservations[key].state is CreateReservationState.ACQUIRED
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
        repository.return_reservation.set()
        with pytest.raises(asyncio.CancelledError):
            await task

    run(scenario())
    assert not provider.requests
    assert not repository.reservations and not repository.rows and not repository.events


def test_cancellation_during_atomic_create_settles_receipt_before_retry():
    class BlockingCommitRepository(MemoryMappingRepository):
        def __init__(self):
            super().__init__()
            self.started = asyncio.Event()
            self.release_commit = asyncio.Event()

        async def create_many_with_audit(self, *, revisions, events, reservation):
            self.started.set()
            await self.release_commit.wait()
            return await super().create_many_with_audit(
                revisions=revisions, events=events, reservation=reservation
            )

    provider = FakeProvider()
    repository = BlockingCommitRepository()
    service, _, _, _, _ = make_service(
        provider=provider, repository=repository,
        suggestion_authorizer=FakeSuggestionAuthorizer(),
    )
    kwargs = {
        "scope": scope(), "source_id": SOURCE_ID,
        "source_revision": SOURCE_REVISION, "object_id": OBJECT_ID,
        "field_id": FIELD_ID, "schema_fingerprint": FINGERPRINT,
        "request_id": REQUEST_ID,
    }

    async def scenario():
        task = asyncio.create_task(service.create_suggestion_drafts(**kwargs))
        await repository.started.wait()
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
        repository.release_commit.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        retry = await service.create_suggestion_drafts(**kwargs)
        assert len(retry) == 2

    run(scenario())
    assert len(provider.requests) == 1
    assert len(repository.rows) == 2
    assert len(repository.events) == 2
    assert not repository.reservations


def test_empty_suggestion_result_is_idempotently_recorded_without_mapping_rows():
    provider = FakeProvider(response=SuggestionResponse(
        provider_id="synthetic-provider", model_id="synthetic-model-v1",
        template_version="template-v1", candidates=(),
    ))
    service, _, _, repository, _ = make_service(
        provider=provider, suggestion_authorizer=FakeSuggestionAuthorizer()
    )
    kwargs = {
        "scope": scope(), "source_id": SOURCE_ID,
        "source_revision": SOURCE_REVISION, "object_id": OBJECT_ID,
        "field_id": FIELD_ID, "schema_fingerprint": FINGERPRINT,
        "request_id": REQUEST_ID,
    }

    first = run(service.create_suggestion_drafts(**kwargs))
    retry = run(service.create_suggestion_drafts(**kwargs))

    assert first == retry == ()
    assert len(provider.requests) == 1
    assert not repository.rows
    assert len(repository.events) == 1
    assert repository.events[0].outcome == "no_candidates"


def test_missing_injected_provider_disables_suggestion_without_side_effects():
    service, _, _, repository, _ = make_service()

    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))

    assert failure.value.code is MappingErrorCode.PROVIDER_FAILED
    assert not repository.rows


def test_target_denial_and_catalog_scope_mismatch_fail_before_persistence():
    denied_targets = FakeTargets(allowed=set())
    service, _, _, repository, _ = make_service(targets=denied_targets)
    with pytest.raises(MappingServiceError) as target_failure:
        create_manual(service)
    assert target_failure.value.code is MappingErrorCode.TARGET_INVALID
    assert not repository.rows

    foreign_catalog = FakeCatalog()
    foreign_catalog.binding = replace(foreign_catalog.binding, tenant_id=TENANT_B)
    foreign_service, _, _, foreign_repository, _ = make_service(catalog=foreign_catalog)
    with pytest.raises(MappingServiceError) as scope_failure:
        create_manual(foreign_service)
    assert scope_failure.value.code is MappingErrorCode.DENIED
    assert not foreign_repository.rows


def test_schema_fingerprint_mismatch_and_stale_source_fail_closed():
    service, _, _, repository, _ = make_service()
    with pytest.raises(MappingServiceError) as fingerprint_failure:
        create_manual(service, schema_fingerprint="fp2_" + "d" * 64)
    assert fingerprint_failure.value.code is MappingErrorCode.STALE
    assert not repository.rows

    with pytest.raises(MappingServiceError) as source_failure:
        create_manual(service, source_revision=SOURCE_REVISION + 1)
    assert source_failure.value.code is MappingErrorCode.NOT_FOUND
    assert not repository.rows


def test_approval_requires_current_exact_action_grant_and_rechecks_before_cas():
    authorizer = FakeDecisionAuthorizer(allowed=True)
    service, _, _, repository, authorizer = make_service(authorizer=authorizer)
    draft = create_manual(service)
    repository.order.clear()
    authorizer.order.clear()
    repository.order = authorizer.order

    decision = decide(service, draft, action=MappingAction.APPROVE)
    snapshot = run(service.get(scope=scope(), mapping_id=draft.mapping_id))

    assert decision.resulting_state is MappingState.APPROVED
    assert snapshot.state is MappingState.APPROVED
    assert authorizer.calls == [{
        "scope": scope(), "action": MappingAction.APPROVE,
        "source_id": SOURCE_ID, "source_revision": SOURCE_REVISION,
        "mapping_id": draft.mapping_id, "mapping_revision": 1, "target_id": TARGET_A,
    }]
    assert repository.order == ["authorize", "decide"]
    assert not repository.events[-1].reason_code


def test_missing_or_revoked_action_grant_denies_without_mapping_or_audit_mutation():
    authorizer = FakeDecisionAuthorizer(allowed=False)
    service, _, _, repository, _ = make_service(authorizer=authorizer)
    draft = create_manual(service)
    before_events = tuple(repository.events)

    with pytest.raises(MappingServiceError) as failure:
        decide(service, draft, action=MappingAction.APPROVE)

    assert failure.value.code is MappingErrorCode.DENIED
    assert run(service.get(scope=scope(), mapping_id=draft.mapping_id)).state is MappingState.DRAFT
    assert tuple(repository.events[:-1]) == before_events
    assert repository.events[-1].action == MappingAction.APPROVE.value
    assert repository.events[-1].outcome == "denied"
    assert repository.events[-1].reason_code == "action_not_authorized"
    assert repository.events[-1].source_revision == SOURCE_REVISION
    assert repository.events[-1].target_id == TARGET_A
    assert not repository.decisions


def test_decision_rejects_stale_revision_and_foreign_tenant_mapping_lookup():
    service, _, _, repository, _ = make_service()
    draft = create_manual(service)
    snapshot = run(service.get(scope=scope(), mapping_id=draft.mapping_id))

    with pytest.raises(MappingServiceError) as stale:
        run(service.decide(
            scope=scope(), mapping_id=draft.mapping_id, expected_revision=2,
            expected_decision_token=snapshot.decision_token,
            action=MappingAction.APPROVE, request_id=REQUEST_ID,
        ))
    assert stale.value.code is MappingErrorCode.CONFLICT

    with pytest.raises(MappingServiceError) as foreign:
        run(service.get(scope=scope(TENANT_B), mapping_id=draft.mapping_id))
    assert foreign.value.code is MappingErrorCode.NOT_FOUND
    assert not repository.decisions


def test_same_decision_with_same_token_is_idempotent_and_conflicting_action_fails():
    service, _, _, repository, _ = make_service()
    draft = create_manual(service)
    initial = run(service.get(scope=scope(), mapping_id=draft.mapping_id))
    first = run(service.decide(
        scope=scope(), mapping_id=draft.mapping_id, expected_revision=1,
        expected_decision_token=initial.decision_token,
        action=MappingAction.APPROVE, request_id=REQUEST_ID,
    ))
    event_count = len(repository.events)

    retry = run(service.decide(
        scope=scope(), mapping_id=draft.mapping_id, expected_revision=1,
        expected_decision_token=initial.decision_token,
        action=MappingAction.APPROVE, request_id="synthetic-retry-2",
    ))
    assert retry == first
    assert len(repository.events) == event_count
    assert len(repository.decisions) == 1

    with pytest.raises(MappingServiceError) as conflict:
        run(service.decide(
            scope=scope(), mapping_id=draft.mapping_id, expected_revision=1,
            expected_decision_token=initial.decision_token,
            action=MappingAction.REJECT, request_id=REQUEST_ID,
        ))
    assert conflict.value.code is MappingErrorCode.CONFLICT
    assert len(repository.decisions) == 1


def test_concurrent_approve_and_reject_with_one_token_has_single_winner():
    service, _, _, repository, _ = make_service()
    draft = create_manual(service)
    initial = run(service.get(scope=scope(), mapping_id=draft.mapping_id))

    async def compete():
        return await asyncio.gather(
            service.decide(
                scope=scope(), mapping_id=draft.mapping_id, expected_revision=1,
                expected_decision_token=initial.decision_token,
                action=MappingAction.APPROVE, request_id="synthetic-approve",
            ),
            service.decide(
                scope=scope(), mapping_id=draft.mapping_id, expected_revision=1,
                expected_decision_token=initial.decision_token,
                action=MappingAction.REJECT, request_id="synthetic-reject",
            ),
            return_exceptions=True,
        )

    outcomes = run(compete())
    assert sum(isinstance(value, MappingServiceError) for value in outcomes) == 1
    assert sum(not isinstance(value, Exception) for value in outcomes) == 1
    assert len(repository.decisions) == 1
    assert len([event for event in repository.events if event.outcome in {"approved", "rejected"}]) == 1


def test_tenant_qualified_list_and_history_never_expose_foreign_rows():
    service, _, _, repository, _ = make_service()
    mapping_a = create_manual(service)
    catalog_b = FakeCatalog()
    catalog_b.binding = replace(catalog_b.binding, tenant_id=TENANT_B)
    service_b, _, _, _, _ = make_service(catalog=catalog_b, repository=repository)
    mapping_b = create_manual(service_b, scope=scope(TENANT_B), target_id=TARGET_B)
    child_a = run(service.revise_manual(
        scope=scope(), mapping_id=mapping_a.mapping_id, expected_revision=1,
        source_revision=SOURCE_REVISION, object_id=OBJECT_ID, field_id=FIELD_ID,
        schema_fingerprint=FINGERPRINT, target_id=TARGET_B, request_id=REQUEST_ID,
    ))

    listed_a = run(service.list_mappings(scope=scope()))
    history_a = run(service.history(scope=scope(), mapping_id=mapping_a.mapping_id))
    assert {row.revision.tenant_id for row in listed_a} == {TENANT_A}
    assert {row.revision.mapping_id for row in listed_a} == {mapping_a.mapping_id}
    assert history_a == (mapping_a, child_a)
    assert repository.rows[(TENANT_B, mapping_b.mapping_id)] == [mapping_b]

    with pytest.raises(MappingServiceError) as foreign_history:
        run(service.history(scope=scope(), mapping_id=mapping_b.mapping_id))
    assert foreign_history.value.code is MappingErrorCode.NOT_FOUND


def test_rejection_reason_is_code_only_and_raw_text_is_rejected():
    service, _, _, repository, _ = make_service()
    draft = create_manual(service)
    decision = decide(
        service, draft, action=MappingAction.REJECT, reason_code="semantic_mismatch"
    )
    assert decision.resulting_state is MappingState.REJECTED
    assert decision.reason_code == "semantic_mismatch"
    assert repository.events[-1].reason_code == "semantic_mismatch"

    another = create_manual(
        service, target_id=TARGET_B, request_id="synthetic-rejection-reason-request-2"
    )
    with pytest.raises(MappingServiceError) as failure:
        decide(
            service, another, action=MappingAction.REJECT,
            reason_code="contains sensitive text",
        )
    assert failure.value.code is MappingErrorCode.INVALID


def test_child_revision_is_immutable_and_does_not_inherit_approval():
    service, _, _, repository, _ = make_service()
    draft = create_manual(service)
    approved = decide(service, draft, action=MappingAction.APPROVE)
    child = run(service.revise_manual(
        scope=scope(), mapping_id=draft.mapping_id, expected_revision=1,
        source_revision=SOURCE_REVISION, object_id=OBJECT_ID, field_id=FIELD_ID,
        schema_fingerprint=FINGERPRINT, target_id=TARGET_B, request_id=REQUEST_ID,
    ))
    snapshot = run(service.get(scope=scope(), mapping_id=draft.mapping_id))

    history = repository.rows[(TENANT_A, draft.mapping_id)]
    assert history[0] == draft
    assert history[1] == child
    assert child.revision == 2 and child.parent_revision == 1
    assert child.target_id == TARGET_B and child.initial_state is MappingState.DRAFT
    assert snapshot.state is MappingState.DRAFT
    assert approved.revision == 1
    assert [event.action for event in repository.events[-2:]] == ["superseded", "revised"]


def test_repository_conflict_or_storage_failure_cannot_partially_decide():
    authorizer = FakeDecisionAuthorizer(allowed=True)
    service, _, _, repository, _ = make_service(authorizer=authorizer)
    draft = create_manual(service)
    repository.force_conflict = True
    before_events = tuple(repository.events)

    with pytest.raises(MappingServiceError) as failure:
        decide(service, draft, action=MappingAction.APPROVE)
    assert failure.value.code is MappingErrorCode.CONFLICT
    assert tuple(repository.events) == before_events
    assert not repository.decisions
    assert run(service.get(scope=scope(), mapping_id=draft.mapping_id)).state is MappingState.DRAFT

    repository.force_conflict = False
    repository.fail_mutation = True
    with pytest.raises(MappingServiceError) as create_failure:
        create_manual(
            service,
            target_id=TARGET_B,
            request_id="synthetic-storage-failure-request-2",
        )
    assert create_failure.value.code is MappingErrorCode.CONFLICT
    assert not any(row.target_id == TARGET_B for rows in repository.rows.values() for row in rows)


def test_invalid_provider_candidates_fail_as_a_batch_without_partial_records():
    provider = FakeProvider(response=SuggestionResponse(
        provider_id="synthetic-provider", model_id="synthetic-model-v1",
        template_version="template-v1",
        candidates=(
            SuggestionCandidate(target_id=TARGET_A, suggestion_id="suggestion-a"),
            SuggestionCandidate(target_id="foreign.target", suggestion_id="suggestion-b"),
        ),
    ))
    targets = FakeTargets(allowed={TARGET_A})
    service, _, _, repository, _ = make_service(
        provider=provider, targets=targets,
        suggestion_authorizer=FakeSuggestionAuthorizer(),
    )

    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))

    assert failure.value.code is MappingErrorCode.TARGET_INVALID
    assert not repository.rows and not repository.events
    assert not repository.reservations


def test_duplicate_suggestion_ids_are_rejected_as_a_batch():
    provider = FakeProvider(response=SuggestionResponse(
        provider_id="synthetic-provider", model_id="synthetic-model-v1",
        template_version="template-v1",
        candidates=(
            SuggestionCandidate(target_id=TARGET_A, suggestion_id="duplicate-suggestion"),
            SuggestionCandidate(target_id=TARGET_B, suggestion_id="duplicate-suggestion"),
        ),
    ))
    service, _, _, repository, _ = make_service(
        provider=provider, suggestion_authorizer=FakeSuggestionAuthorizer()
    )
    with pytest.raises(MappingServiceError) as failure:
        run(service.create_suggestion_drafts(
            scope=scope(), source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=OBJECT_ID, field_id=FIELD_ID, schema_fingerprint=FINGERPRINT,
            request_id=REQUEST_ID,
        ))
    assert failure.value.code is MappingErrorCode.INVALID
    assert not repository.rows and not repository.events and not repository.reservations
