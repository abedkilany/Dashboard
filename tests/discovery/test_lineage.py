"""Synthetic-only behavior tests for lineage and drift impact."""

from uuid import UUID

import pytest

from dashboard_api.discovery.lineage import (
    LineageState, MappingEvidence, ObservationState, materialize_lineage,
    schema_change_impact,
)
from dashboard_api.security.tenant_authorization import AuthorizationDenied, TenantScope

TENANT = UUID("00000000-0000-0000-0000-000000000001")
OTHER = UUID("00000000-0000-0000-0000-000000000002")
SCOPE = TenantScope(tenant_id=TENANT, subject="synthetic-actor")


def evidence(**overrides):
    values = dict(tenant_id=TENANT, source_id="src-a", source_revision=4,
                  object_id="obj-a", field_id="fld-a", schema_fingerprint="fp-a",
                  mapping_id="map-a", mapping_revision=3, target_id="metric-a",
                  state="approved", approved_by="actor-a", approved_at="2030-01-01T00:00:00Z")
    values.update(overrides)
    return MappingEvidence(**values)


def test_approved_lineage_retains_provenance_and_deduplicates_replay():
    item = evidence()
    edges = materialize_lineage((item, item), scope=SCOPE,
                                current_revisions={("src-a", "obj-a"): (4, "fp-a")})
    assert len(edges) == 1
    assert edges[0].state is LineageState.EFFECTIVE
    assert edges[0].evidence.approved_by == "actor-a"
    assert edges[0].evidence.mapping_revision == 3


def test_unapproved_mapping_is_not_effective_lineage():
    edges = materialize_lineage((evidence(state="suggested"),), scope=SCOPE,
                                current_revisions={("src-a", "obj-a"): (4, "fp-a")})
    assert edges == ()


def test_revision_or_fingerprint_drift_marks_historical_edge_stale():
    edges = materialize_lineage((evidence(),), scope=SCOPE,
                                current_revisions={("src-a", "obj-a"): (5, "fp-b")})
    assert edges[0].state is LineageState.STALE


@pytest.mark.parametrize("observation,fingerprint", [
    (ObservationState.PRESENT, "fp-b"),
    (ObservationState.ABSENT, None),
    (ObservationState.UNSUPPORTED, None),
    (ObservationState.UNAVAILABLE, None),
])
def test_schema_change_impact_identifies_mapping_without_inference(observation, fingerprint):
    impact = schema_change_impact((evidence(),), scope=SCOPE, source_id="src-a",
                                 source_revision=5, object_id="obj-a",
                                 previous_fingerprint="fp-a", observation=observation,
                                 observed_fingerprint=fingerprint)
    assert impact.affected_mapping_ids == ("map-a",)
    assert impact.affected_targets == ("metric-a",)
    assert impact.observation is observation
    assert impact.observed_fingerprint == fingerprint


def test_unchanged_schema_has_no_impact_and_distinct_target_edges_survive():
    cases = (evidence(), evidence(mapping_id="map-b", mapping_revision=1,
                                  field_id="fld-b", target_id="metric-a"))
    impact = schema_change_impact(cases, scope=SCOPE, source_id="src-a",
                                  source_revision=4, object_id="obj-a",
                                  previous_fingerprint="fp-a", observation=ObservationState.PRESENT,
                                  observed_fingerprint="fp-a")
    edges = materialize_lineage(cases, scope=SCOPE,
                                current_revisions={("src-a", "obj-a"): (4, "fp-a")})
    assert impact.affected_mapping_ids == ()
    assert len(edges) == 2


def test_cross_tenant_evidence_fails_closed_without_disclosing_it():
    with pytest.raises(AuthorizationDenied):
        materialize_lineage((evidence(tenant_id=OTHER, target_id="foreign-metric"),),
                            scope=SCOPE, current_revisions={})
