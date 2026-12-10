"""Synthetic cross-layer workflow behavior tests; authored, NOT_RUN.

The test composes existing domain functions with in-memory ports and explicitly
projects mapping decisions into lineage evidence. That projection is synthetic;
it does not demonstrate production persistence or service wiring.
"""

import asyncio
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from dashboard_api.connectors.contract import OperationResult, SourceIdentity
from dashboard_api.discovery.catalog import CatalogDiscovery, DiscoveryState
from dashboard_api.discovery.catalog_contract import CatalogRequest, catalog_identity
from dashboard_api.discovery.lineage import (
    CurrentSchemaEvidence, LineageState, MappingEvidence, MappingHead,
    ObservationState, materialize_lineage,
)
from dashboard_api.discovery.mapping import (
    CatalogFieldBinding, CreateReservationState, MappingAction,
    MappingCreateReceipt, MappingCreateReservation, MappingDecision,
    MappingErrorCode, MappingService, MappingServiceError, MappingSnapshot,
    MappingState, SuggestionAuthorization, SuggestionCandidate,
    SuggestionResponse,
)
from dashboard_api.discovery.reconciliation import (
    FieldDataState, MappingBinding, ReconciliationState,
    classify_field_data_state, reconcile_mapping,
)
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_A = UUID("00000000-0000-0000-0000-00000000000a")
TENANT_B = UUID("00000000-0000-0000-0000-00000000000b")
SOURCE_ID = "synthetic-source-a"
SOURCE_REVISION = 7
SUBJECT = "synthetic-reviewer-a"
TARGET_ID = "synthetic.metric.accounts"
SCOPE_A = TenantScope(TENANT_A, SUBJECT)
SCOPE_B = TenantScope(TENANT_B, "synthetic-reviewer-b")
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def run(awaitable):
    return asyncio.run(awaitable)


class MetadataOnlyAdapter:
    """Metadata fake has no source row-read or source-write API."""

    def __init__(self):
        self.calls = []
        self.row_reads = 0
        self.source_writes = 0

    async def discover_catalog(self, source, *, scope, source_revision,
                               request, page_token, limits):
        self.calls.append((scope, source.source_id, source_revision, request))
        object_id, fingerprint = catalog_identity(
            schema_name="sales", object_name="accounts", object_type="table",
            fields=(("balance", "decimal", True),),
        )
        return OperationResult(
            rows=({
                "schema_name": "sales", "object_name": "accounts",
                "object_type": "table", "row_query_supported": True,
                "object_id": object_id, "fingerprint": fingerprint,
                "fields": ({"name": "balance", "native_type": "decimal",
                            "nullable": True, "field_id": "fld1_" + "0" * 64},),
            },), row_count=1, result_bytes=256,
        )


class BindingResolver:
    def __init__(self):
        self.bindings = {}
        self.calls = []

    async def resolve_field(self, *, scope, source_id, source_revision,
                            object_id, field_id):
        self.calls.append((scope, source_id, source_revision, object_id, field_id))
        binding = self.bindings.get((source_id, source_revision, object_id, field_id))
        if binding is not None and binding.tenant_id != scope.tenant_id:
            return None
        return binding


class TargetAuthorizer:
    async def is_target_authorized(self, *, scope, target_id):
        return scope.tenant_id == TENANT_A and target_id == TARGET_ID


class SuggestionAuthorizer:
    async def is_authorized(self, **kwargs):
        return SuggestionAuthorization(
            allowed=True,
            approved_purpose=kwargs["purpose"],
            approved_destination_id=kwargs["destination_id"],
            approved_metadata_fingerprint=kwargs["metadata_fingerprint"],
        )


class DecisionAuthorizer:
    def __init__(self):
        self.calls = []

    async def is_authorized(self, **kwargs):
        self.calls.append(kwargs)
        return kwargs["scope"].tenant_id == TENANT_A and kwargs["action"] is MappingAction.APPROVE


class FakeProvider:
    def __init__(self):
        self.requests = []

    async def suggest(self, request):
        self.requests.append(request)
        return SuggestionResponse(
            provider_id="synthetic-provider", model_id="synthetic-model",
            template_version="synthetic-template",
            candidates=(SuggestionCandidate(
                target_id=TARGET_ID, suggestion_id="synthetic-suggestion-1",
            ),),
        )


class MemoryRepository:
    """Tenant-keyed synthetic port; it does not establish durable atomicity."""

    def __init__(self):
        self.rows = {}
        self.states = {}
        self.decisions = {}
        self.events = []
        self.reservations = {}
        self.receipts = {}

    async def reserve_create_request(self, *, tenant_id, source_id, request_id,
                                     request_fingerprint, lease_seconds):
        key = tenant_id, source_id, request_id
        receipt = self.receipts.get(key)
        if receipt is not None:
            state = (CreateReservationState.COMPLETED
                     if receipt.request_fingerprint == request_fingerprint
                     else CreateReservationState.CONFLICT)
            return MappingCreateReservation(state, tenant_id, source_id, request_id,
                                            request_fingerprint, receipt=receipt)
        if key in self.reservations:
            return MappingCreateReservation(CreateReservationState.IN_PROGRESS,
                                            tenant_id, source_id, request_id,
                                            request_fingerprint)
        reservation = MappingCreateReservation(
            CreateReservationState.ACQUIRED, tenant_id, source_id, request_id,
            request_fingerprint, reservation_token="synthetic-owner",
            lease_expires_at=NOW + timedelta(seconds=lease_seconds),
        )
        self.reservations[key] = reservation
        return reservation

    async def release_create_reservation(self, *, reservation):
        key = reservation.tenant_id, reservation.source_id, reservation.request_id
        if self.reservations.get(key) == reservation:
            self.reservations.pop(key)

    async def fence_create_reservation(self, *, reservation, reason_code):
        key = reservation.tenant_id, reservation.source_id, reservation.request_id
        self.reservations.pop(key, None)

    async def create_many_with_audit(self, *, revisions, events, reservation):
        key = reservation.tenant_id, reservation.source_id, reservation.request_id
        if self.reservations.get(key) != reservation:
            return None
        if any((row.tenant_id, row.mapping_id) in self.rows for row in revisions):
            return None
        for row in revisions:
            self.rows[(row.tenant_id, row.mapping_id)] = row
            self.states[(row.tenant_id, row.mapping_id)] = row.initial_state
        self.events.extend(events)
        receipt = MappingCreateReceipt(
            reservation.tenant_id, reservation.source_id, reservation.request_id,
            reservation.request_fingerprint, tuple(revisions),
        )
        self.receipts[key] = receipt
        self.reservations.pop(key)
        return tuple(revisions)

    async def get_latest(self, *, tenant_id, mapping_id):
        key = tenant_id, mapping_id
        revision = self.rows.get(key)
        if revision is None:
            return None
        return MappingSnapshot(revision, self.states[key], self.decisions.get(key))

    async def decide_with_audit(self, *, tenant_id, mapping_id, expected_revision,
                                expected_state, expected_token, decision, event):
        key = tenant_id, mapping_id
        latest = await self.get_latest(tenant_id=tenant_id, mapping_id=mapping_id)
        if (latest is None or latest.revision.revision != expected_revision
                or latest.state is not expected_state
                or latest.decision_token != expected_token):
            return False
        self.states[key] = decision.resulting_state
        self.decisions[key] = decision
        self.events.append(event)
        return True

    async def append_authorization_denial(self, *, tenant_id, event):
        if event.tenant_id == tenant_id:
            self.events.append(event)


def prepare_workflow():
    adapter = MetadataOnlyAdapter()
    source = SourceIdentity(
        source_id=SOURCE_ID, engine="postgresql",
        secret_ref="secret://synthetic/source-a",
    )
    page = run(CatalogDiscovery(adapter).page(
        source, scope=SCOPE_A, source_revision=SOURCE_REVISION,
        request=CatalogRequest(schema_name="sales", object_name="accounts"),
    ))
    obj, field = page.items[0], page.items[0].fields[0]
    resolver = BindingResolver()
    resolver.bindings[(SOURCE_ID, SOURCE_REVISION, obj.object_id, field.field_id)] = CatalogFieldBinding(
        tenant_id=TENANT_A, source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
        object_id=obj.object_id, field_id=field.field_id,
        schema_fingerprint=obj.fingerprint, schema_name=obj.schema_name,
        object_name=obj.object_name, object_type=obj.object_type.value,
        field_name=field.name, native_type=field.native_type, nullable=field.nullable,
    )
    provider, repository, decision_authorizer = FakeProvider(), MemoryRepository(), DecisionAuthorizer()
    service = MappingService(
        catalog=resolver, targets=TargetAuthorizer(), repository=repository,
        decision_authorizer=decision_authorizer, suggestion_provider=provider,
        suggestion_authorizer=SuggestionAuthorizer(),
        suggestion_destination_id="synthetic-destination", now=lambda: NOW,
    )
    return adapter, page, obj, field, resolver, provider, repository, decision_authorizer, service


def test_discovery_suggestion_approval_reconciliation_and_lineage_provenance():
    adapter, page, obj, field, resolver, provider, repository, decision_authorizer, service = prepare_workflow()
    suggestions = run(service.create_suggestion_drafts(
        scope=SCOPE_A, source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
        object_id=obj.object_id, field_id=field.field_id,
        schema_fingerprint=obj.fingerprint, request_id="synthetic-suggest-request",
    ))
    assert len(suggestions) == 1
    suggested = suggestions[0]
    before_decision = run(service.get(scope=SCOPE_A, mapping_id=suggested.mapping_id))
    assert before_decision.state is MappingState.SUGGESTED

    decision = run(service.decide(
        scope=SCOPE_A, mapping_id=suggested.mapping_id,
        expected_revision=suggested.revision,
        expected_decision_token=before_decision.decision_token,
        action=MappingAction.APPROVE, request_id="synthetic-approve-request",
    ))
    after_decision = run(service.get(scope=SCOPE_A, mapping_id=suggested.mapping_id))
    assert decision.resulting_state is MappingState.APPROVED
    assert after_decision.state is MappingState.APPROVED
    assert decision_authorizer.calls[-1]["scope"] == SCOPE_A
    assert decision_authorizer.calls[-1]["action"] is MappingAction.APPROVE
    assert decision_authorizer.calls[-1]["source_revision"] == SOURCE_REVISION
    assert decision_authorizer.calls[-1]["mapping_id"] == suggested.mapping_id
    assert decision_authorizer.calls[-1]["mapping_revision"] == suggested.revision
    assert decision_authorizer.calls[-1]["target_id"] == TARGET_ID

    reconciliation = reconcile_mapping(
        MappingBinding(TENANT_A, SOURCE_ID, SOURCE_REVISION, obj.object_id,
                       field.field_id, obj.fingerprint, approved=True),
        page, scope=SCOPE_A,
    )
    assert reconciliation.state is ReconciliationState.CURRENT and reconciliation.effective

    # Synthetic projection across the current ports; production composition is not tested.
    evidence = MappingEvidence(
        tenant_id=TENANT_A, source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
        object_id=obj.object_id, field_id=field.field_id,
        schema_fingerprint=obj.fingerprint, mapping_id=suggested.mapping_id,
        mapping_revision=suggested.revision, target_id=TARGET_ID, state="approved",
        approved_by=decision.actor_subject, approved_at=decision.occurred_at.isoformat(),
    )
    edges = materialize_lineage(
        (evidence,), scope=SCOPE_A,
        current_schemas=(CurrentSchemaEvidence(
            TENANT_A, SOURCE_ID, obj.object_id, SOURCE_REVISION, obj.fingerprint,
        ),),
        mapping_heads=(MappingHead(
            TENANT_A, suggested.mapping_id, suggested.revision, "approved",
        ),),
    )
    assert len(edges) == 1 and edges[0].state is LineageState.EFFECTIVE
    assert edges[0].evidence.approved_by == SUBJECT
    assert edges[0].evidence.approved_at == decision.occurred_at.isoformat()
    assert edges[0].evidence.mapping_revision == suggested.revision
    assert provider.requests[0].metadata.field_name == field.name
    assert provider.requests[0].metadata.native_type == field.native_type
    assert len(page.items) == 1 and len(page.items[0].fields) == 1
    assert len(repository.events) == 2  # suggestion and explicit approval
    assert adapter.row_reads == 0 and adapter.source_writes == 0
    assert all(call[0].tenant_id == TENANT_A for call in resolver.calls)


def test_cross_tenant_suggestion_attempt_does_not_dispatch_or_create_success():
    adapter, page, obj, field, resolver, provider, repository, _, service = prepare_workflow()
    with pytest.raises(MappingServiceError) as denied:
        run(service.create_suggestion_drafts(
            scope=SCOPE_B, source_id=SOURCE_ID, source_revision=SOURCE_REVISION,
            object_id=obj.object_id, field_id=field.field_id,
            schema_fingerprint=obj.fingerprint, request_id="tenant-b-guess",
        ))
    assert denied.value.code in (MappingErrorCode.DENIED, MappingErrorCode.NOT_FOUND)
    assert not provider.requests and not repository.rows and not repository.receipts
    assert not repository.events  # no cross-tenant success or denial projection
    assert adapter.row_reads == 0 and adapter.source_writes == 0
    assert resolver.calls[-1][0] == SCOPE_B


def test_unavailable_absent_null_and_numeric_zero_keep_distinct_states():
    _, page, obj, field, *_ = prepare_workflow()
    binding = MappingBinding(TENANT_A, SOURCE_ID, SOURCE_REVISION, obj.object_id,
                             field.field_id, obj.fingerprint, approved=True)
    unavailable = reconcile_mapping(binding, None, scope=SCOPE_A)
    assert unavailable.state is ReconciliationState.UNAVAILABLE and unavailable.effective

    absent_page = replace(page, items=(), state=DiscoveryState.ABSENT)
    absent = reconcile_mapping(binding, absent_page, scope=SCOPE_A)
    assert absent.state is ReconciliationState.MISSING and not absent.effective

    assert classify_field_data_state(present=False, available=True) is FieldDataState.MISSING
    assert classify_field_data_state(present=True, available=True, value=None) is FieldDataState.NULL
    assert classify_field_data_state(present=True, available=True, value=0) is FieldDataState.ZERO
    assert classify_field_data_state(present=False, available=False) is FieldDataState.UNAVAILABLE
