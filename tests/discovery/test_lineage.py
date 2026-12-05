"""Synthetic-only behavior tests for lineage and drift impact."""

from uuid import UUID

import pytest

from dashboard_api.discovery.lineage import (
    CurrentSchemaEvidence, LineageState, MappingEvidence, MappingHead,
    ObservationState, materialize_lineage,
    schema_change_impact,
)
from dashboard_api.security.tenant_authorization import AuthorizationDenied, TenantScope

TENANT = UUID("00000000-0000-0000-0000-000000000001")
OTHER = UUID("00000000-0000-0000-0000-000000000002")
SCOPE = TenantScope(tenant_id=TENANT, subject="synthetic-actor")
OBJECT_A = "cat2_" + "a" * 64
FIELD_A = "fld1_" + "b" * 64
FP_A = "fp2_" + "c" * 64
FP_B = "fp2_" + "d" * 64


def current_schema(**overrides):
    values = dict(tenant_id=TENANT, source_id="src-a", object_id=OBJECT_A,
                  source_revision=4, schema_fingerprint=FP_A)
    values.update(overrides)
    return CurrentSchemaEvidence(**values)


def head(**overrides):
    values = dict(tenant_id=TENANT, mapping_id="map-a", revision=3, state="approved")
    values.update(overrides)
    return MappingHead(**values)


def evidence(**overrides):
    values = dict(tenant_id=TENANT, source_id="src-a", source_revision=4,
                  object_id=OBJECT_A, field_id=FIELD_A, schema_fingerprint=FP_A,
                  mapping_id="map-a", mapping_revision=3, target_id="metric-a",
                  state="approved", approved_by="actor-a", approved_at="2030-01-01T00:00:00Z")
    values.update(overrides)
    return MappingEvidence(**values)


def test_approved_lineage_retains_provenance_and_deduplicates_replay():
    item = evidence()
    edges = materialize_lineage((item, item), scope=SCOPE,
                                current_schemas=(current_schema(),), mapping_heads=(head(),))
    assert len(edges) == 1
    assert edges[0].state is LineageState.EFFECTIVE
    assert edges[0].evidence.approved_by == "actor-a"
    assert edges[0].evidence.mapping_revision == 3


def test_unapproved_mapping_is_not_effective_lineage():
    edges = materialize_lineage((evidence(state="suggested"),), scope=SCOPE,
                                current_schemas=(current_schema(),), mapping_heads=(head(),))
    assert edges == ()


def test_revision_or_fingerprint_drift_marks_historical_edge_stale():
    edges = materialize_lineage((evidence(),), scope=SCOPE,
                                current_schemas=(current_schema(source_revision=5, schema_fingerprint=FP_B),),
                                mapping_heads=(head(),))
    assert edges[0].state is LineageState.STALE


def test_omitted_or_unavailable_schema_is_not_confirmed_stale():
    item = evidence()
    omitted = materialize_lineage((item,), scope=SCOPE, current_schemas=(), mapping_heads=(head(),))
    assert omitted[0].state is LineageState.UNAVAILABLE
    assert omitted[0].observation is ObservationState.UNAVAILABLE
    assert omitted[0].evidence.approved_by == item.approved_by
    assert omitted[0].evidence.approved_at == item.approved_at

    explicit = materialize_lineage(
        (item,), scope=SCOPE,
        current_schemas=(current_schema(
            schema_fingerprint=None, observation=ObservationState.UNAVAILABLE,
        ),),
        mapping_heads=(head(),),
    )
    assert explicit[0].state is LineageState.UNAVAILABLE
    assert explicit[0].observation is ObservationState.UNAVAILABLE


def test_unsupported_and_absent_schema_observations_remain_distinct():
    item = evidence()
    unsupported = materialize_lineage(
        (item,), scope=SCOPE,
        current_schemas=(current_schema(
            schema_fingerprint=None, observation=ObservationState.UNSUPPORTED,
        ),),
        mapping_heads=(head(),),
    )
    assert unsupported[0].state is LineageState.UNSUPPORTED
    assert unsupported[0].observation is ObservationState.UNSUPPORTED

    absent = materialize_lineage(
        (item,), scope=SCOPE,
        current_schemas=(current_schema(
            schema_fingerprint=None, observation=ObservationState.ABSENT,
        ),),
        mapping_heads=(head(),),
    )
    assert absent[0].state is LineageState.STALE
    assert absent[0].observation is ObservationState.ABSENT


def test_approved_historical_revision_is_stale_after_child_exists():
    old = evidence(mapping_revision=3)
    child_head = head(revision=4)
    edges = materialize_lineage((old,), scope=SCOPE,
                                current_schemas=(current_schema(),), mapping_heads=(child_head,))
    assert edges[0].state is LineageState.STALE


def test_conflicting_duplicate_provenance_is_rejected_not_last_write_wins():
    with pytest.raises(ValueError, match="conflicting duplicate lineage"):
        materialize_lineage((evidence(), evidence(schema_fingerprint=FP_B)),
                            scope=SCOPE, current_schemas=(current_schema(),),
                            mapping_heads=(head(),))


def test_conflicting_current_schema_facts_are_rejected():
    with pytest.raises(ValueError, match="conflicting current schema"):
        materialize_lineage((evidence(),), scope=SCOPE,
                            current_schemas=(current_schema(), current_schema(schema_fingerprint=FP_B)),
                            mapping_heads=(head(),))


def test_foreign_tenant_current_revision_evidence_is_denied():
    with pytest.raises(AuthorizationDenied):
        materialize_lineage((evidence(),), scope=SCOPE,
                            current_schemas=(current_schema(tenant_id=OTHER),),
                            mapping_heads=(head(),))


@pytest.mark.parametrize("observation,fingerprint", [
    (ObservationState.PRESENT, FP_B),
    (ObservationState.ABSENT, None),
])
def test_schema_change_impact_identifies_mapping_without_inference(observation, fingerprint):
    impact = schema_change_impact((evidence(),), scope=SCOPE, source_id="src-a",
                                 source_revision=5, object_id=OBJECT_A,
                                 previous_fingerprint=FP_A, observation=observation,
                                 observed_fingerprint=fingerprint)
    assert impact.affected_mapping_ids == ("map-a",)
    assert impact.affected_targets == ("metric-a",)
    assert impact.observation is observation
    assert impact.observed_fingerprint == fingerprint


@pytest.mark.parametrize("observation", [
    ObservationState.UNSUPPORTED,
    ObservationState.UNAVAILABLE,
])
def test_unknown_schema_observation_preserves_state_without_confirming_impact(observation):
    impact = schema_change_impact((evidence(),), scope=SCOPE, source_id="src-a",
                                  source_revision=5, object_id=OBJECT_A,
                                  previous_fingerprint=FP_A, observation=observation,
                                  observed_fingerprint=None)
    assert impact.observation is observation
    assert impact.affected_mapping_ids == ()
    assert impact.affected_targets == ()


def test_unchanged_schema_has_no_impact_and_distinct_target_edges_survive():
    cases = (evidence(), evidence(mapping_id="map-b", mapping_revision=1,
                                  field_id="fld1_" + "e" * 64, target_id="metric-a"))
    impact = schema_change_impact(cases, scope=SCOPE, source_id="src-a",
                                  source_revision=4, object_id=OBJECT_A,
                                  previous_fingerprint=FP_A, observation=ObservationState.PRESENT,
                                  observed_fingerprint=FP_A)
    edges = materialize_lineage(cases, scope=SCOPE,
                                current_schemas=(current_schema(),),
                                mapping_heads=(head(), head(mapping_id="map-b", revision=1),))
    assert impact.affected_mapping_ids == ()
    assert len(edges) == 2


def test_invalid_scope_and_observation_fail_even_with_empty_evidence():
    with pytest.raises(AuthorizationDenied):
        schema_change_impact((), scope=None, source_id="src-a", source_revision=1,
                             object_id=OBJECT_A, previous_fingerprint=FP_A,
                             observation=ObservationState.ABSENT, observed_fingerprint=None)
    with pytest.raises(ValueError, match="invalid schema impact evidence"):
        schema_change_impact((), scope=SCOPE, source_id="src-a", source_revision=1,
                             object_id=OBJECT_A, previous_fingerprint=FP_A,
                             observation="unsupported", observed_fingerprint=None)
    with pytest.raises(AuthorizationDenied):
        materialize_lineage((), scope=None, current_schemas=(), mapping_heads=())


@pytest.mark.parametrize("changes", [
    {"source_revision": 0},
    {"object_id": "obj-a"},
    {"field_id": "fld-a"},
    {"schema_fingerprint": "fp-a"},
    {"mapping_id": ""},
    {"mapping_revision": 0},
    {"target_id": "unsafe target"},
    {"state": "owner"},
    {"approved_by": None},
    {"approved_at": None},
])
def test_malformed_mapping_evidence_never_creates_effective_lineage(changes):
    with pytest.raises(ValueError):
        materialize_lineage((evidence(**changes),), scope=SCOPE,
                            current_schemas=(current_schema(),), mapping_heads=(head(),))


@pytest.mark.parametrize("current,heads", [
    ((current_schema(object_id="obj-a"),), (head(),)),
    ((current_schema(source_revision=0),), (head(),)),
    ((current_schema(observation="unknown"),), (head(),)),
    ((current_schema(),), (head(revision=0),)),
    ((current_schema(),), (head(state="owner"),)),
])
def test_malformed_current_schema_or_head_evidence_fails_closed(current, heads):
    with pytest.raises(ValueError):
        materialize_lineage((evidence(),), scope=SCOPE,
                            current_schemas=current, mapping_heads=heads)


def test_present_observation_requires_a_fingerprint():
    with pytest.raises(ValueError, match="invalid schema impact evidence"):
        schema_change_impact((), scope=SCOPE, source_id="src-a", source_revision=1,
                             object_id=OBJECT_A, previous_fingerprint=FP_A,
                             observation=ObservationState.PRESENT, observed_fingerprint=None)


@pytest.mark.parametrize("changes", [
    {"source_id": "unsafe source"},
    {"source_revision": 0},
    {"object_id": "obj-a"},
    {"previous_fingerprint": "fp-a"},
    {"observed_fingerprint": "fp-b"},
])
def test_schema_impact_rejects_non_catalog_ids_and_invalid_revisions(changes):
    values = dict(
        source_id="src-a", source_revision=4, object_id=OBJECT_A,
        previous_fingerprint=FP_A, observation=ObservationState.PRESENT,
        observed_fingerprint=FP_A,
    )
    values.update(changes)
    with pytest.raises(ValueError, match="invalid schema impact evidence"):
        schema_change_impact((), scope=SCOPE, **values)


def test_cross_tenant_evidence_fails_closed_without_disclosing_it():
    with pytest.raises(AuthorizationDenied):
        materialize_lineage((evidence(tenant_id=OTHER, target_id="foreign-metric"),),
                            scope=SCOPE, current_schemas=(), mapping_heads=())
