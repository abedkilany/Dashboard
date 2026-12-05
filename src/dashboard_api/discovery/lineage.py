"""Tenant scoped lineage evidence and schema drift impact calculations.

This module is deliberately value-free: callers supply approved mapping
provenance and observed schema fingerprints, never source rows or credentials.
It is an in-memory domain boundary; persistence and decision authorization are
provided by integration layers.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from dashboard_api.security.tenant_authorization import AuthorizationDenied, TenantScope


class LineageState(StrEnum):
    EFFECTIVE = "effective"
    STALE = "stale"


class ObservationState(StrEnum):
    PRESENT = "present"
    ABSENT = "absent"
    UNSUPPORTED = "unsupported"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class MappingEvidence:
    """Immutable provenance for an explicitly approved mapping revision."""

    tenant_id: UUID
    source_id: str
    source_revision: int
    object_id: str
    field_id: str
    schema_fingerprint: str
    mapping_id: str
    mapping_revision: int
    target_id: str
    state: str
    approved_by: str | None
    approved_at: str | None


@dataclass(frozen=True, slots=True)
class LineageEdge:
    evidence: MappingEvidence
    state: LineageState


@dataclass(frozen=True, slots=True)
class SchemaImpact:
    tenant_id: UUID
    source_id: str
    source_revision: int
    object_id: str
    previous_fingerprint: str
    observed_fingerprint: str | None
    observation: ObservationState
    affected_mapping_ids: tuple[str, ...]
    affected_targets: tuple[str, ...]


def _check_scope(scope: TenantScope, tenant_id: UUID) -> None:
    if not isinstance(scope, TenantScope) or scope.tenant_id != tenant_id:
        raise AuthorizationDenied("lineage access denied")


def materialize_lineage(
    evidence: tuple[MappingEvidence, ...], *, scope: TenantScope,
    current_revisions: dict[tuple[str, str], tuple[int, str]],
) -> tuple[LineageEdge, ...]:
    """Return deduplicated edges; only approved evidence is effective.

    ``current_revisions`` maps (source_id, object_id) to the current source
    revision and fingerprint. Its provider must be tenant scoped.
    """
    edges: dict[tuple[object, ...], LineageEdge] = {}
    for item in evidence:
        _check_scope(scope, item.tenant_id)
        if item.state != "approved":
            continue
        current = current_revisions.get((item.source_id, item.object_id))
        state = LineageState.EFFECTIVE if current == (item.source_revision, item.schema_fingerprint) else LineageState.STALE
        key = (item.tenant_id, item.source_id, item.source_revision, item.object_id,
               item.field_id, item.mapping_id, item.mapping_revision, item.target_id)
        edges[key] = LineageEdge(item, state)
    return tuple(edges[key] for key in sorted(edges, key=lambda key: tuple(map(str, key))))


def schema_change_impact(
    evidence: tuple[MappingEvidence, ...], *, scope: TenantScope,
    source_id: str, source_revision: int, object_id: str,
    previous_fingerprint: str, observation: ObservationState,
    observed_fingerprint: str | None,
) -> SchemaImpact:
    """Identify mappings made stale by a changed/absent/unsupported object."""
    affected: dict[tuple[str, int, str], MappingEvidence] = {}
    for item in evidence:
        _check_scope(scope, item.tenant_id)
        if (item.state == "approved" and item.source_id == source_id
                and item.object_id == object_id
                and item.schema_fingerprint == previous_fingerprint
                and (item.source_revision != source_revision
                     or observation != ObservationState.PRESENT
                     or observed_fingerprint != previous_fingerprint)):
            affected[(item.mapping_id, item.mapping_revision, item.target_id)] = item
    mappings = tuple(sorted({entry.mapping_id for entry in affected.values()}))
    targets = tuple(sorted({entry.target_id for entry in affected.values()}))
    return SchemaImpact(scope.tenant_id, source_id, source_revision, object_id,
                        previous_fingerprint, observed_fingerprint, observation,
                        mappings, targets)
