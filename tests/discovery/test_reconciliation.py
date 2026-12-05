"""Pure reconciliation behavior; synthetic metadata only, authored NOT_RUN."""

from uuid import UUID

import pytest

from dashboard_api.discovery.catalog import CatalogPage, DiscoveryState
from dashboard_api.discovery.catalog_contract import (
    CatalogField,
    CatalogObject,
    CatalogObjectType,
    catalog_identity,
    field_identity,
)
from dashboard_api.discovery.reconciliation import (
    MappingBinding,
    ReconciliationState,
    reconcile_mapping,
)

TENANT = UUID("00000000-0000-0000-0000-000000000001")
SOURCE = "synthetic-source"


def make_binding(*, approved=True, stale=False):
    object_id, fingerprint = catalog_identity(
        schema_name="sales", object_name="orders", object_type="table",
        fields=(("status", "text", True),),
    )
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
    return CatalogPage(tenant, source, revision, items, None, state)


def test_matching_approved_binding_remains_effective():
    binding, object_id, fingerprint, field_id = make_binding()
    field = CatalogField(name="status", native_type="text", nullable=True, field_id=field_id)
    result = reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field]))
    assert result.state is ReconciliationState.CURRENT
    assert result.effective is True


def test_missing_and_changed_field_are_non_effective():
    binding, _, fingerprint, _ = make_binding()
    missing = reconcile_mapping(binding, page(binding))
    assert missing.state is ReconciliationState.MISSING
    assert not missing.effective

    changed = reconcile_mapping(binding, page(binding, fingerprint="fp2_" + "b" * 64,
                                               fields=[CatalogField(
                                                   name="status", native_type="text", nullable=True,
                                                   field_id=binding.field_id,
                                               )]))
    assert changed.state is ReconciliationState.CHANGED
    assert not changed.effective


def test_ambiguous_and_single_replacement_are_never_selected():
    binding, *_ = make_binding()
    candidate_a, candidate_b = "fld1_" + "a" * 64, "fld1_" + "b" * 64
    candidate_fields = [
        CatalogField(name="candidate_a", native_type="text", nullable=True, field_id=candidate_a),
        CatalogField(name="candidate_b", native_type="text", nullable=True, field_id=candidate_b),
    ]
    ambiguous_page = page(binding, fields=candidate_fields)
    ambiguous = reconcile_mapping(binding, ambiguous_page,
                                  candidate_field_ids=(candidate_a, candidate_b))
    assert ambiguous.state is ReconciliationState.AMBIGUOUS
    assert ambiguous.candidate_field_ids == (candidate_a, candidate_b)
    assert not ambiguous.effective
    single = reconcile_mapping(binding, ambiguous_page, candidate_field_ids=(candidate_a,))
    assert single.state is ReconciliationState.CHANGED
    assert not single.effective


def test_unavailable_preserves_effectiveness_and_is_not_missing():
    binding, *_ = make_binding()
    unavailable = reconcile_mapping(binding, None)
    assert unavailable.state is ReconciliationState.UNAVAILABLE
    assert unavailable.effective is True
    assert reconcile_mapping(binding, page(binding, state=DiscoveryState.UNAVAILABLE)).state is ReconciliationState.UNAVAILABLE
    assert reconcile_mapping(binding, page(binding, revision=5)).state is ReconciliationState.SOURCE_REVISION_CHANGED


def test_scope_mismatch_fails_closed_and_staleness_does_not_clear_on_reappearance():
    binding, _, fingerprint, field_id = make_binding(stale=True)
    field = CatalogField(name="status", native_type="text", nullable=True, field_id=field_id)
    with pytest.raises(ValueError, match="scope mismatch"):
        reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field],
                                        tenant=UUID("00000000-0000-0000-0000-000000000002")))
    result = reconcile_mapping(binding, page(binding, fingerprint=fingerprint, fields=[field]))
    assert result.state is ReconciliationState.CHANGED
    assert not result.effective
