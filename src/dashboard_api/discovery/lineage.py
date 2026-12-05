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
class CurrentSchemaEvidence:
    """Tenant-qualified current catalog state supplied by discovery."""

    tenant_id: UUID
    source_id: str
    object_id: str
    source_revision: int
    schema_fingerprint: str


@dataclass(frozen=True, slots=True)
class MappingHead:
    """Tenant-qualified latest revision/state for an immutable mapping."""

    tenant_id: UUID
    mapping_id: str
    revision: int
    state: str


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
    if (not isinstance(scope, TenantScope) or not isinstance(scope.tenant_id, UUID)
            or not isinstance(scope.subject, str) or not scope.subject
            or scope.tenant_id != tenant_id):
        raise AuthorizationDenied("lineage access denied")


def materialize_lineage(
    evidence: tuple[MappingEvidence, ...], *, scope: TenantScope,
    current_schemas: tuple[CurrentSchemaEvidence, ...],
    mapping_heads: tuple[MappingHead, ...],
) -> tuple[LineageEdge, ...]:
    """Return deduplicated edges; only the current approved revision is effective.

    Both catalog state and mapping heads carry tenant identity and are checked
    here rather than relying on an unqualified caller-provided dictionary.
    """
    schemas = _unique_by_identity(
        current_schemas, lambda value: (value.tenant_id, value.source_id, value.object_id),
        "conflicting current schema evidence",
    )
    heads = _unique_by_identity(
        mapping_heads, lambda value: (value.tenant_id, value.mapping_id),
        "conflicting mapping head evidence",
    )
    for value in (*current_schemas, *mapping_heads):
        _check_scope(scope, value.tenant_id)
    edges: dict[tuple[object, ...], LineageEdge] = {}
    for item in evidence:
        _check_scope(scope, item.tenant_id)
        if item.state != "approved":
            continue
        schema = schemas.get((item.tenant_id, item.source_id, item.object_id))
        head = heads.get((item.tenant_id, item.mapping_id))
        state = LineageState.EFFECTIVE if (
            schema is not None
            and (schema.source_revision, schema.schema_fingerprint)
                == (item.source_revision, item.schema_fingerprint)
            and head is not None and head.revision == item.mapping_revision
            and head.state == "approved"
        ) else LineageState.STALE
        key = (item.tenant_id, item.source_id, item.source_revision, item.object_id,
               item.field_id, item.mapping_id, item.mapping_revision, item.target_id)
        edge = LineageEdge(item, state)
        if key in edges and edges[key].evidence != item:
            raise ValueError("conflicting duplicate lineage provenance")
        edges[key] = edge
    return tuple(edges[key] for key in sorted(edges, key=lambda key: tuple(map(str, key))))


def _unique_by_identity(values, key_for, error: str):
    indexed = {}
    for value in values:
        key = key_for(value)
        if key in indexed and indexed[key] != value:
            raise ValueError(error)
        indexed[key] = value
    return indexed


def schema_change_impact(
    evidence: tuple[MappingEvidence, ...], *, scope: TenantScope,
    source_id: str, source_revision: int, object_id: str,
    previous_fingerprint: str, observation: ObservationState,
    observed_fingerprint: str | None,
) -> SchemaImpact:
    """Identify mappings affected by confirmed fingerprint drift or absence.

    Unsupported and unavailable observations are retained in the result but
    do not confirm schema impact. A source revision change by itself is not
    evidence that this object's schema changed.
    """
    _check_scope(scope, scope.tenant_id if isinstance(scope, TenantScope) else None)
    if (not isinstance(source_id, str) or not source_id
            or type(source_revision) is not int or source_revision < 1
            or not isinstance(object_id, str) or not object_id
            or not isinstance(previous_fingerprint, str) or not previous_fingerprint
            or not isinstance(observation, ObservationState)
            or (observed_fingerprint is not None
                and (not isinstance(observed_fingerprint, str) or not observed_fingerprint))
            or (observation is ObservationState.PRESENT and observed_fingerprint is None)
            or (observation is not ObservationState.PRESENT and observed_fingerprint is not None)):
        raise ValueError("invalid schema impact evidence")
    affected: dict[tuple[str, int, str], MappingEvidence] = {}
    confirmed_change = (
        observation is ObservationState.ABSENT
        or (observation is ObservationState.PRESENT
            and observed_fingerprint != previous_fingerprint)
    )
    for item in evidence:
        _check_scope(scope, item.tenant_id)
        if (item.state == "approved" and item.source_id == source_id
                and item.object_id == object_id
                and item.schema_fingerprint == previous_fingerprint
                and confirmed_change):
            key = (item.mapping_id, item.mapping_revision, item.target_id)
            if key in affected and affected[key] != item:
                raise ValueError("conflicting duplicate impact provenance")
            affected[key] = item
    mappings = tuple(sorted({entry.mapping_id for entry in affected.values()}))
    targets = tuple(sorted({entry.target_id for entry in affected.values()}))
    return SchemaImpact(scope.tenant_id, source_id, source_revision, object_id,
                        previous_fingerprint, observed_fingerprint, observation,
                        mappings, targets)
