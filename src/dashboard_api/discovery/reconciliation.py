"""Fail-closed reconciliation of mapping bindings against catalog observations.

This module is a pure decision function: it does not persist mappings, grant
approval, or infer a replacement field. Candidate IDs are advisory evidence
from a separately reviewed matcher and are only used to distinguish ambiguous
from missing/changed outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from .catalog import CatalogPage, DiscoveryState


class ReconciliationState(StrEnum):
    CURRENT = "current"
    MISSING = "missing"
    CHANGED = "changed"
    AMBIGUOUS = "ambiguous"
    UNAVAILABLE = "unavailable"
    SOURCE_REVISION_CHANGED = "source_revision_changed"


@dataclass(frozen=True)
class MappingBinding:
    """Minimum immutable identity needed to reconcile one mapping revision."""

    tenant_id: UUID
    source_id: str
    source_revision: int
    object_id: str
    field_id: str
    schema_fingerprint: str
    approved: bool
    previously_stale: bool = False


@dataclass(frozen=True)
class ReconciliationResult:
    state: ReconciliationState
    effective: bool
    candidate_field_ids: tuple[str, ...] = ()


def reconcile_mapping(
    binding: MappingBinding,
    observation: CatalogPage | None,
    *,
    candidate_field_ids: tuple[str, ...] = (),
) -> ReconciliationResult:
    """Compare an immutable mapping with one tenant/source catalog observation.

    ``observation=None`` means discovery was unavailable. It preserves the
    binding's existing effectiveness; it is never interpreted as an empty
    catalog. A mismatch in observation scope raises a generic ValueError.
    """
    candidates = tuple(dict.fromkeys(candidate_field_ids))
    if observation is None:
        return ReconciliationResult(
            ReconciliationState.UNAVAILABLE,
            effective=binding.approved and not binding.previously_stale,
        )

    if observation.tenant_id != binding.tenant_id or observation.source_id != binding.source_id:
        raise ValueError("catalog observation scope mismatch")
    if observation.source_revision != binding.source_revision:
        return ReconciliationResult(ReconciliationState.SOURCE_REVISION_CHANGED, False)
    if observation.state in (DiscoveryState.UNAVAILABLE, DiscoveryState.UNSUPPORTED):
        return ReconciliationResult(
            ReconciliationState.UNAVAILABLE,
            effective=binding.approved and not binding.previously_stale,
        )

    observed_field_ids = {
        field.field_id for item in observation.items for field in item.fields
    }
    if not set(candidates) <= observed_field_ids:
        raise ValueError("candidate field is outside catalog observation")
    objects = {item.object_id: item for item in observation.items}
    obj = objects.get(binding.object_id)
    if obj is None:
        return _missing_or_candidates(binding, candidates)

    fields = {item.field_id for item in obj.fields}
    if binding.field_id not in fields:
        return _missing_or_candidates(binding, candidates)

    if obj.fingerprint != binding.schema_fingerprint:
        return ReconciliationResult(ReconciliationState.CHANGED, False)
    if binding.previously_stale:
        # Reappearance or restoration of old metadata never restores approval.
        return ReconciliationResult(ReconciliationState.CHANGED, False)
    return ReconciliationResult(
        ReconciliationState.CURRENT,
        effective=binding.approved,
    )


def _missing_or_candidates(
    binding: MappingBinding, candidate_field_ids: tuple[str, ...]
) -> ReconciliationResult:
    if len(candidate_field_ids) > 1:
        return ReconciliationResult(ReconciliationState.AMBIGUOUS, False, candidate_field_ids)
    if candidate_field_ids:
        # Even one proposed replacement requires a new explicit mapping.
        return ReconciliationResult(ReconciliationState.CHANGED, False, candidate_field_ids)
    return ReconciliationResult(ReconciliationState.MISSING, False)
