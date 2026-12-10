"""Pure reconciliation behavior; synthetic metadata only, authored NOT_RUN."""

from uuid import UUID
from decimal import Decimal

import pytest

from dashboard_api.discovery.catalog import (
    CatalogPage, DiscoveryState, exact_lookup_object_ids, scoped_object_identity,
)
from dashboard_api.discovery.catalog_contract import (
    CatalogField,
    CatalogObject,
    CatalogObjectType,
    catalog_identity,
    field_identity,
)
from dashboard_api.discovery.reconciliation import (
    FieldDataState,
    MappingBinding,
    ReconciliationState,
    classify_field_data_state,
    reconcile_mapping,
)
from dashboard_api.security.tenant_authorization import TenantScope

TENANT = UUID("00000000-0000-0000-0000-000000000001")
SOURCE = "synthetic-source"
SCOPE = TenantScope(TENANT, "synthetic-user")


def make_binding(*, approved=True, stale=False):
    object_id, fingerprint = catalog_identity(
        schema_name="sales", object_name="orders", object_type="table",
        fields=(("status", "text", True),),
    )
    object_id = scoped_object_identity(tenant_id=TENANT, source_id=SOURCE,
                                       source_revision=4, object_id=object_id)
    field_id = field_identity(tenant_id=str(TENANT), source_id=SOURCE,
                              source_revision=4, object_id=object_id, name="status")
    binding = MappingBinding(TENANT, SOURCE, 4, object_id, field_id,
                             fingerprint, approved, stale)
    # This binding factory keeps its catalog identity coupled to the synthetic fixture.
    return binding, object_id, fingerprint, field_id


def page(binding, *, fingerprint=None, fields=None, state=DiscoveryState.PRESENT,
         revision=4, tenant=TENANT, source=SOURCE):
    object_id = binding.object_id
    fingerprint = fingerprint or binding.schema_fingerprint
    items = () if fields is None else (CatalogObject(
        schema_name="sales", object_name="orders", object_type=CatalogObjectType.TABLE,
        row_query_supported=True, object_id=object_id, fingerprint=fingerprint,
        fields=tuple(fields),
    ),)
    exact_ids = exact_lookup_object_ids(tenant_id=tenant, source_id=source,
                                        source_revision=revision, schema_name="sales", object_name="orders")
    return CatalogPage(tenant, source, revision, items, None, state,
                       exact_ids if state is DiscoveryState.ABSENT else ())


def unsupported_page(binding):
    return CatalogPage(TENANT, SOURCE, 4, (CatalogObject(
        schema_name="sales", object_name="orders", object_type=CatalogObjectType.UNSUPPORTED,
        row_query_supported=False, object_id=binding.object_id,
        fingerprint=binding.schema_fingerprint, fields=(),
    ),), None, DiscoveryState.UNSUPPORTED, exact_lookup_object_ids(
        tenant_id=TENANT, source_id=SOURCE, source_revision=4,
        schema_name="sales", object_name="orders",
    ))


def test_matching_approved_binding_remains_effective():
    binding, object_id, fingerprint, field_id = make_binding()
    field = CatalogField(name="status", native_type="text", nullable=True, field_id=field_id)
    result = reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field]), scope=SCOPE)
    assert result.state is ReconciliationState.CURRENT
    assert result.effective is True


def test_missing_and_changed_field_are_non_effective():
    binding, _, fingerprint, _ = make_binding()
    missing = reconcile_mapping(binding, page(binding, state=DiscoveryState.ABSENT), scope=SCOPE)
    assert missing.state is ReconciliationState.MISSING
    assert not missing.effective

    empty = reconcile_mapping(binding, page(binding, state=DiscoveryState.EMPTY), scope=SCOPE)
    assert empty.state is ReconciliationState.UNKNOWN
    assert empty.effective is binding.approved


def test_partial_catalog_pages_do_not_prove_a_bound_object_missing():
    binding, *_ = make_binding()
    unrelated = CatalogObject(
        schema_name="sales", object_name="customers", object_type=CatalogObjectType.TABLE,
        row_query_supported=True, object_id="cat2_" + "a" * 64,
        fingerprint="fp2_" + "b" * 64, fields=(),
    )
    for next_token in ("next-page", None):
        partial = CatalogPage(
            TENANT, SOURCE, 4, (unrelated,), next_token, DiscoveryState.PRESENT,
        )
        result = reconcile_mapping(binding, partial, scope=SCOPE)
        assert result.state is ReconciliationState.UNKNOWN
        assert result.effective

    # Exact-object ABSENT remains authoritative and invalidates effectiveness.
    exact_absence = reconcile_mapping(
        binding, page(binding, state=DiscoveryState.ABSENT), scope=SCOPE,
    )
    assert exact_absence.state is ReconciliationState.MISSING
    assert not exact_absence.effective

    changed = reconcile_mapping(binding, page(binding, fingerprint="fp2_" + "b" * 64,
                                               fields=[CatalogField(
                                                   name="status", native_type="text", nullable=True,
                                                   field_id=binding.field_id,
                                               )]), scope=SCOPE)
    assert changed.state is ReconciliationState.CHANGED
    assert not changed.effective


def test_absence_is_bound_to_exact_object_and_cannot_invalidate_another_mapping():
    for approved, stale in ((True, False), (False, False), (True, True)):
        binding, *_ = make_binding(approved=approved, stale=stale)
        other_ids = exact_lookup_object_ids(
            tenant_id=TENANT, source_id=SOURCE, source_revision=4,
            schema_name="sales", object_name="customers",
        )
        for ids in (other_ids, ()):
            unrelated = CatalogPage(TENANT, SOURCE, 4, (), None, DiscoveryState.ABSENT, ids)
            result = reconcile_mapping(binding, unrelated, scope=SCOPE)
            assert result.state is ReconciliationState.UNKNOWN
            assert result.effective is (approved and not stale)
        exact = reconcile_mapping(binding, page(binding, state=DiscoveryState.ABSENT), scope=SCOPE)
        assert exact.state is ReconciliationState.MISSING and not exact.effective


def test_ambiguous_and_single_replacement_are_never_selected():
    binding, *_ = make_binding()
    candidate_a, candidate_b = "fld1_" + "a" * 64, "fld1_" + "b" * 64
    candidate_fields = [
        CatalogField(name="candidate_a", native_type="text", nullable=True, field_id=candidate_a),
        CatalogField(name="candidate_b", native_type="text", nullable=True, field_id=candidate_b),
    ]
    ambiguous_page = page(binding, fields=candidate_fields)
    ambiguous = reconcile_mapping(binding, ambiguous_page,
                                  scope=SCOPE, candidate_field_ids=(candidate_a, candidate_b))
    assert ambiguous.state is ReconciliationState.AMBIGUOUS
    assert ambiguous.candidate_field_ids == (candidate_a, candidate_b)
    assert not ambiguous.effective
    single = reconcile_mapping(binding, ambiguous_page, scope=SCOPE, candidate_field_ids=(candidate_a,))
    assert single.state is ReconciliationState.CHANGED
    assert not single.effective


def test_unavailable_preserves_effectiveness_and_is_not_missing():
    binding, *_ = make_binding()
    unavailable = reconcile_mapping(binding, None, scope=SCOPE)
    assert unavailable.state is ReconciliationState.UNAVAILABLE
    assert unavailable.effective is True
    unavailable_page = CatalogPage(TENANT, SOURCE, 4, (), None, DiscoveryState.UNAVAILABLE)
    assert reconcile_mapping(binding, unavailable_page, scope=SCOPE).state is ReconciliationState.UNAVAILABLE
    assert reconcile_mapping(binding, unsupported_page(binding), scope=SCOPE).state is ReconciliationState.UNSUPPORTED
    assert reconcile_mapping(
        binding, page(binding, revision=5, fields=()), scope=SCOPE
    ).state is ReconciliationState.SOURCE_REVISION_CHANGED
    field = CatalogField(name="status", native_type="text", nullable=True, field_id=binding.field_id)
    with pytest.raises(ValueError, match="scope mismatch"):
        reconcile_mapping(binding, page(binding, fields=[field], source="other-source"), scope=SCOPE)


def test_scope_mismatch_fails_closed_and_staleness_does_not_clear_on_reappearance():
    binding, _, fingerprint, field_id = make_binding(stale=True)
    field = CatalogField(name="status", native_type="text", nullable=True, field_id=field_id)
    with pytest.raises(ValueError, match="scope mismatch"):
        reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field],
                                        tenant=UUID("00000000-0000-0000-0000-000000000002")), scope=SCOPE)
    foreign_scope = TenantScope(UUID("00000000-0000-0000-0000-000000000002"), "synthetic-user")
    with pytest.raises(ValueError, match="scope mismatch"):
        reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field],
                                        tenant=foreign_scope.tenant_id), scope=foreign_scope)
    result = reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field]), scope=SCOPE)
    assert result.state is ReconciliationState.CHANGED
    assert not result.effective


def test_candidate_ids_must_be_exact_and_belong_to_bound_object():
    binding, _, _, _ = make_binding()
    candidate = "fld1_" + "a" * 64
    other_object_id = "cat2_" + "c" * 64
    other_field = CatalogField(name="status", native_type="text", nullable=True, field_id=candidate)
    other_object = CatalogObject(
        schema_name="sales", object_name="replacement", object_type=CatalogObjectType.TABLE,
        row_query_supported=True, object_id=other_object_id,
        fingerprint="fp2_" + "d" * 64, fields=(other_field,),
    )
    observation = CatalogPage(TENANT, SOURCE, 4, (other_object,), None, DiscoveryState.PRESENT)
    with pytest.raises(ValueError, match="bound object"):
        reconcile_mapping(binding, observation, scope=SCOPE, candidate_field_ids=(candidate,))
    with pytest.raises(ValueError, match="invalid candidate"):
        reconcile_mapping(binding, observation, scope=SCOPE, candidate_field_ids=("F" + candidate,))
    with pytest.raises(ValueError, match="duplicate candidate"):
        reconcile_mapping(binding, observation, scope=SCOPE, candidate_field_ids=(candidate, candidate))


def test_current_unapproved_binding_is_not_effective_and_field_states_stay_distinct():
    binding, _, fingerprint, field_id = make_binding(approved=False)
    field = CatalogField(name="status", native_type="text", nullable=True, field_id=field_id)
    result = reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field]), scope=SCOPE)
    assert result.state is ReconciliationState.CURRENT
    assert not result.effective
    assert classify_field_data_state(present=False, available=True) is FieldDataState.MISSING
    assert classify_field_data_state(present=True, available=True, value=None) is FieldDataState.NULL
    assert classify_field_data_state(present=True, available=True, value=0) is FieldDataState.ZERO
    assert classify_field_data_state(present=True, available=True, value=Decimal("0")) is FieldDataState.ZERO
    assert classify_field_data_state(present=True, available=True, value="0") is FieldDataState.VALUE
    assert classify_field_data_state(present=True, available=True, value=False) is FieldDataState.VALUE
    assert classify_field_data_state(present=True, available=False, value=0) is FieldDataState.UNAVAILABLE


def test_malformed_page_state_combination_is_rejected():
    binding, *_ = make_binding()
    malformed = page(binding, state=DiscoveryState.PRESENT)
    with pytest.raises(ValueError, match="invalid catalog observation state"):
        reconcile_mapping(binding, malformed, scope=SCOPE)
