"""Fail-closed reconciliation of mapping bindings against catalog observations.

This module is a pure decision function: it does not persist mappings, grant
approval, or infer a replacement field. Candidate IDs are advisory evidence
from a separately reviewed matcher and are only used to distinguish ambiguous
from missing/changed outcomes. Candidate IDs must be unique T01 field handles
from the mapping's bound object; this contract rejects duplicates and does not
define matcher behavior.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
import re
from uuid import UUID

from .catalog import CatalogPage, DiscoveryState
from .catalog_contract import CatalogField, CatalogObject
from dashboard_api.security.tenant_authorization import TenantScope


class ReconciliationState(StrEnum):
    CURRENT = "current"
    UNKNOWN = "unknown"
    MISSING = "missing"
    CHANGED = "changed"
    AMBIGUOUS = "ambiguous"
    UNAVAILABLE = "unavailable"
    UNSUPPORTED = "unsupported"
    SOURCE_REVISION_CHANGED = "source_revision_changed"


class FieldDataState(StrEnum):
    """Explicit value-state vocabulary; this module never reads source rows."""

    MISSING = "missing"
    NULL = "null"
    ZERO = "zero"
    VALUE = "value"
    UNAVAILABLE = "unavailable"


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
    scope: TenantScope,
    candidate_field_ids: tuple[str, ...] = (),
) -> ReconciliationResult:
    """Compare an immutable mapping with one tenant/source catalog observation.

    ``observation=None`` means discovery was unavailable. It preserves the
    binding's existing effectiveness; it is never interpreted as an empty
    catalog. A mismatch in observation scope raises a generic ValueError.
    """
    _validate_binding(binding)
    if (not isinstance(scope, TenantScope) or not isinstance(scope.subject, str) or not scope.subject
            or scope.tenant_id != binding.tenant_id):
        raise ValueError("catalog observation scope mismatch")
    if not isinstance(candidate_field_ids, tuple):
        raise ValueError("invalid candidate field collection")
    candidates = candidate_field_ids
    if any(not isinstance(item, str) or re.fullmatch(r"fld1_[a-f0-9]{64}", item) is None
           for item in candidates):
        raise ValueError("invalid candidate field")
    if len(candidates) != len(set(candidates)):
        raise ValueError("duplicate candidate field")
    if observation is None:
        return ReconciliationResult(
            ReconciliationState.UNAVAILABLE,
            effective=binding.approved and not binding.previously_stale,
        )

    _validate_observation(observation)
    if observation.tenant_id != scope.tenant_id or observation.tenant_id != binding.tenant_id or observation.source_id != binding.source_id:
        raise ValueError("catalog observation scope mismatch")
    if observation.source_revision != binding.source_revision:
        return ReconciliationResult(ReconciliationState.SOURCE_REVISION_CHANGED, False)
    if observation.state is DiscoveryState.UNAVAILABLE:
        return ReconciliationResult(
            ReconciliationState.UNAVAILABLE,
            effective=binding.approved and not binding.previously_stale,
        )
    if observation.state in (DiscoveryState.ABSENT, DiscoveryState.UNSUPPORTED):
        if binding.object_id not in observation.exact_object_ids:
            return ReconciliationResult(
                ReconciliationState.UNKNOWN,
                effective=binding.approved and not binding.previously_stale,
            )
        if observation.state is DiscoveryState.UNSUPPORTED:
            return ReconciliationResult(ReconciliationState.UNSUPPORTED, False)

    # Only ABSENT is emitted by discovery for an exact schema/object lookup.
    # PRESENT is a page of positive observations and may be one page of a
    # broader catalog; EMPTY likewise describes a broad empty listing. Neither
    # proves that a particular previously mapped object is gone.
    if observation.state is DiscoveryState.EMPTY:
        return ReconciliationResult(
            ReconciliationState.UNKNOWN,
            effective=binding.approved and not binding.previously_stale,
        )

    bound_object = next((item for item in observation.items if item.object_id == binding.object_id), None)
    observed_field_ids = set() if bound_object is None else {field.field_id for field in bound_object.fields}
    if not set(candidates) <= observed_field_ids:
        raise ValueError("candidate field is outside bound object")
    objects = {item.object_id: item for item in observation.items}
    obj = objects.get(binding.object_id)
    if obj is None:
        if observation.state is DiscoveryState.PRESENT:
            return ReconciliationResult(
                ReconciliationState.UNKNOWN,
                effective=binding.approved and not binding.previously_stale,
            )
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
    _binding: MappingBinding, candidate_field_ids: tuple[str, ...]
) -> ReconciliationResult:
    if len(candidate_field_ids) > 1:
        return ReconciliationResult(ReconciliationState.AMBIGUOUS, False, candidate_field_ids)
    if candidate_field_ids:
        # Even one proposed replacement requires a new explicit mapping.
        return ReconciliationResult(ReconciliationState.CHANGED, False, candidate_field_ids)
    return ReconciliationResult(ReconciliationState.MISSING, False)


def classify_field_data_state(*, present: bool, available: bool, value: object = None) -> FieldDataState:
    """Preserve absent, unavailable, null, numeric zero, and other values distinctly.

    Callers must supply observations from an independently authorized value
    path. Reconciliation and catalog discovery do not fetch or sample rows.
    """
    if type(present) is not bool or type(available) is not bool:
        raise ValueError("invalid field observation state")
    if not available:
        return FieldDataState.UNAVAILABLE
    if not present:
        return FieldDataState.MISSING
    if value is None:
        return FieldDataState.NULL
    if type(value) in (int, float, Decimal) and value == 0:
        return FieldDataState.ZERO
    return FieldDataState.VALUE


def _validate_binding(binding: MappingBinding) -> None:
    if (not isinstance(binding, MappingBinding) or not isinstance(binding.tenant_id, UUID)
            or not isinstance(binding.source_id, str)
            or re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", binding.source_id) is None
            or type(binding.source_revision) is not int or binding.source_revision < 1
            or not isinstance(binding.object_id, str)
            or re.fullmatch(r"cat2_[a-f0-9]{64}", binding.object_id) is None
            or not isinstance(binding.field_id, str)
            or re.fullmatch(r"fld1_[a-f0-9]{64}", binding.field_id) is None
            or not isinstance(binding.schema_fingerprint, str)
            or re.fullmatch(r"fp2_[a-f0-9]{64}", binding.schema_fingerprint) is None
            or type(binding.approved) is not bool or type(binding.previously_stale) is not bool):
        raise ValueError("invalid mapping binding")


def _validate_observation(observation: CatalogPage) -> None:
    if (not isinstance(observation, CatalogPage) or not isinstance(observation.tenant_id, UUID)
            or not isinstance(observation.source_id, str)
            or re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", observation.source_id) is None
            or type(observation.source_revision) is not int or observation.source_revision < 1
            or not isinstance(observation.state, DiscoveryState)
            or not isinstance(observation.items, tuple)
            or not isinstance(observation.exact_object_ids, tuple)
            or any(not isinstance(handle, str) or re.fullmatch(r"cat2_[a-f0-9]{64}", handle) is None
                   for handle in observation.exact_object_ids)
            or len(set(observation.exact_object_ids)) != len(observation.exact_object_ids)
            or (observation.next_page_token is not None and
                (not isinstance(observation.next_page_token, str) or len(observation.next_page_token) > 2048))):
        raise ValueError("invalid catalog observation")
    objects = set()
    for item in observation.items:
        if (not isinstance(item, CatalogObject)
                or not isinstance(item.object_id, str) or re.fullmatch(r"cat2_[a-f0-9]{64}", item.object_id) is None
                or not isinstance(item.fingerprint, str)
                or re.fullmatch(r"fp2_[a-f0-9]{64}", item.fingerprint) is None
                or not isinstance(item.fields, tuple)):
            raise ValueError("invalid catalog observation")
        if item.object_id in objects:
            raise ValueError("invalid catalog observation")
        objects.add(item.object_id)
        if any(not isinstance(field, CatalogField) for field in item.fields):
            raise ValueError("invalid catalog observation")
        field_ids = [field.field_id for field in item.fields]
        if (any(not isinstance(field_id, str) or re.fullmatch(r"fld1_[a-f0-9]{64}", field_id) is None
                for field_id in field_ids) or len(field_ids) != len(set(field_ids))):
            raise ValueError("invalid catalog observation")
    has_items = bool(observation.items)
    has_next = observation.next_page_token is not None
    if observation.state is DiscoveryState.PRESENT and not (has_items or has_next):
        raise ValueError("invalid catalog observation state")
    if observation.state in (DiscoveryState.ABSENT, DiscoveryState.EMPTY) and (has_items or has_next):
        raise ValueError("invalid catalog observation state")
    if observation.state is DiscoveryState.UNAVAILABLE and (has_items or has_next):
        raise ValueError("invalid catalog observation state")
    if observation.state is DiscoveryState.UNSUPPORTED and (
        len(observation.items) != 1
        or getattr(observation.items[0].object_type, "value", None) != "unsupported"
    ):
        raise ValueError("invalid catalog observation state")
