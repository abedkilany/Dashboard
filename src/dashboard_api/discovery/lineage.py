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
    if not isinstance(scope, TenantScope) or scope.tenant_id != tenant_id:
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
            key = (item.mapping_id, item.mapping_revision, item.target_id)
            if key in affected and affected[key] != item:
                raise ValueError("conflicting duplicate impact provenance")
            affected[key] = item
    mappings = tuple(sorted({entry.mapping_id for entry in affected.values()}))
    targets = tuple(sorted({entry.target_id for entry in affected.values()}))
    return SchemaImpact(scope.tenant_id, source_id, source_revision, object_id,
                        previous_fingerprint, observed_fingerprint, observation,
                        mappings, targets)
