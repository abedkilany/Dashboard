"""Tenant-scoped, versioned source-to-platform mapping policy.

This module defines policy and persistence/provider ports only. Production
repository, verified membership/credential composition, decision-role policy,
and external provider adoption remain unimplemented (W02 DEBT-01 stays OPEN).
Repository mutations must commit mapping state and sanitized audit events
atomically; this module does not claim a durable implementation of that port.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from hashlib import sha256
import json
import re
from typing import Protocol
from uuid import UUID, uuid4

from .catalog_contract import CatalogObjectType
from dashboard_api.security.tenant_authorization import TenantScope


class MappingErrorCode(StrEnum):
    INVALID = "MAPPING_INVALID"
    NOT_FOUND = "MAPPING_NOT_FOUND"
    DENIED = "MAPPING_ACCESS_DENIED"
    CONFLICT = "MAPPING_REVISION_CONFLICT"
    STALE = "MAPPING_SOURCE_STALE"
    PROVIDER_FAILED = "MAPPING_SUGGESTION_UNAVAILABLE"
    TARGET_INVALID = "MAPPING_TARGET_INVALID"
    PERSISTENCE_FAILED = "MAPPING_PERSISTENCE_UNAVAILABLE"


class MappingServiceError(Exception):
    """Stable mapping failure; never contains provider or source diagnostics."""

    def __init__(self, code: MappingErrorCode) -> None:
        self.code = code
        super().__init__(code.value)


class MappingMethod(StrEnum):
    MANUAL = "manual"
    AI_SUGGESTED = "ai_suggested"


class MappingState(StrEnum):
    DRAFT = "draft"
    SUGGESTED = "suggested"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class MappingAction(StrEnum):
    APPROVE = "mapping.approve"
    REJECT = "mapping.reject"


@dataclass(frozen=True, slots=True)
class CatalogFieldBinding:
    """Trusted field identity returned by a current tenant-scoped catalog lookup."""

    tenant_id: UUID
    source_id: str
    source_revision: int
    object_id: str
    field_id: str
    schema_fingerprint: str
    schema_name: str
    object_name: str
    object_type: str
    field_name: str
    native_type: str
    nullable: bool


class CatalogFieldResolver(Protocol):
    """Resolve a field under a current source revision and metadata grant."""

    async def resolve_field(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        object_id: str,
        field_id: str,
    ) -> CatalogFieldBinding | None: ...


class MappingTargetAuthorizer(Protocol):
    """Check that a platform target exists and is visible to this tenant."""

    async def is_target_authorized(self, *, scope: TenantScope, target_id: str) -> bool: ...


@dataclass(frozen=True, slots=True)
class MappingRevision:
    """Immutable mapping content revision; decisions are separate append-only events."""

    mapping_id: str
    tenant_id: UUID
    source_id: str
    source_revision: int
    object_id: str
    field_id: str
    schema_fingerprint: str
    target_id: str
    method: MappingMethod
    revision: int
    parent_revision: int | None
    created_by: str
    created_at: datetime
    initial_state: MappingState
    provider_id: str | None = None
    model_id: str | None = None
    template_version: str | None = None
    input_fingerprint: str | None = None
    suggestion_id: str | None = None


@dataclass(frozen=True, slots=True)
class MappingDecision:
    """Immutable decision event for one exact mapping revision."""

    mapping_id: str
    tenant_id: UUID
    source_id: str
    source_revision: int
    revision: int
    target_id: str
    action: MappingAction
    resulting_state: MappingState
    expected_token: str
    actor_subject: str
    occurred_at: datetime
    request_id: str
    reason_code: str | None = None


@dataclass(frozen=True, slots=True)
class MappingAuditEvent:
    """Allowlisted audit payload. Raw provider output and reason text are excluded."""

    tenant_id: UUID
    source_id: str
    source_revision: int
    mapping_id: str | None
    revision: int | None
    target_id: str | None
    actor_subject: str
    action: str
    outcome: str
    request_id: str
    schema_fingerprint: str
    occurred_at: datetime
    expected_token: str | None = None
    reason_code: str | None = None


@dataclass(frozen=True, slots=True)
class MappingSnapshot:
    """Latest immutable content revision plus state derived from its decision log."""

    revision: MappingRevision
    state: MappingState
    latest_decision: MappingDecision | None = None

    @property
    def decision_token(self) -> str:
        """Opaque compare-and-swap token for this exact revision/state."""
        request_id = self.latest_decision.request_id if self.latest_decision else "initial"
        material = json.dumps(
            ["mapping-decision-token-v1", self.revision.mapping_id,
             self.revision.revision, self.state.value, request_id],
            separators=(",", ":"),
        ).encode("utf-8")
        return "mdt1_" + sha256(material).hexdigest()


@dataclass(frozen=True, slots=True)
class MappingCreateReceipt:
    """Idempotent create result keyed by tenant/source/request identity."""

    tenant_id: UUID
    source_id: str
    request_id: str
    request_fingerprint: str
    revisions: tuple[MappingRevision, ...]


class CreateReservationState(StrEnum):
    ACQUIRED = "acquired"
    COMPLETED = "completed"
    IN_PROGRESS = "in_progress"
    FENCED = "fenced"
    CONFLICT = "conflict"


@dataclass(frozen=True, slots=True)
class MappingCreateReservation:
    """Atomic tenant/source/request claim or completed create receipt."""

    state: CreateReservationState
    tenant_id: UUID
    source_id: str
    request_id: str
    request_fingerprint: str
    reservation_token: str | None = None
    lease_expires_at: datetime | None = None
    receipt: MappingCreateReceipt | None = None


class MappingRepository(Protocol):
    """Tenant-qualified CAS port with same-transaction audit guarantees.

    The W01 metadata schema contains tenant and generic audit tables only; this
    protocol is the explicit future mapping persistence/migration seam, not a
    durable storage implementation. Implementations must atomically create
    mapping revision(s), create-request receipt and audit records. The unique
    idempotency key is `(tenant_id, source_id, request_id)`; same key and
    fingerprint returns the original revisions, while a different fingerprint
    conflicts. A reservation has an owner token and a future UTC lease expiry
    no more than 300 seconds ahead; active long-running work must renew it.
    Implementations must fence expired owners from commit and atomically reclaim
    an expired claim only after verifying its prior owner is stale, so process
    failure cannot strand a request forever. If provider cancellation is not
    confirmed, the repository fences the owner token and leaves the key
    non-dispatchable until safe operator recovery. Provider destinations must
    honor the stable idempotency key across a fenced retry/recovery. Release is owner-token-qualified.
    The policy service rejects naive, expired, non-UTC, and overlong lease data.
    ``decide_with_audit`` compares
    expected revision and state, rechecks the current action authorization for
    the decision's exact subject/tenant/source/revision/mapping/revision/target
    tuple in the same authority domain as the compare-and-swap, then appends
    the decision and sanitized audit event in one transaction. If production
    composition cannot provide that same-authority-domain gate, it must fail
    closed; the service's action preflight is not an atomicity claim. Production
    composition must perform/recheck the current action authorization from the
    decision actor and resource inside the commit operation itself, or refuse.
    ``create_child_with_audit`` compares the current revision and appends an
    immutable child revision with its audit event atomically. No in-place
    mutation is allowed. The production implementation is intentionally not
    supplied here; see W02 DEBT-01.
    """

    async def get_latest(
        self, *, tenant_id: UUID, mapping_id: str
    ) -> MappingSnapshot | None: ...

    async def list_latest(
        self, *, tenant_id: UUID, limit: int
    ) -> tuple[MappingSnapshot, ...]: ...

    async def get_history(
        self, *, tenant_id: UUID, mapping_id: str
    ) -> tuple[MappingRevision, ...] | None: ...

    async def reserve_create_request(
        self, *, tenant_id: UUID, source_id: str, request_id: str,
        request_fingerprint: str, lease_seconds: int,
    ) -> MappingCreateReservation: ...

    async def release_create_reservation(
        self, *, reservation: MappingCreateReservation
    ) -> None: ...

    async def fence_create_reservation(
        self, *, reservation: MappingCreateReservation, reason_code: str
    ) -> None: ...

    async def create_many_with_audit(
        self,
        *,
        revisions: tuple[MappingRevision, ...],
        events: tuple[MappingAuditEvent, ...],
        reservation: MappingCreateReservation,
    ) -> tuple[MappingRevision, ...] | None: ...

    async def create_child_with_audit(
        self,
        *,
        tenant_id: UUID,
        mapping_id: str,
        expected_revision: int,
        revision: MappingRevision,
        events: tuple[MappingAuditEvent, ...],
    ) -> bool: ...

    async def decide_with_audit(
        self,
        *,
        tenant_id: UUID,
        mapping_id: str,
        expected_revision: int,
        expected_state: MappingState,
        expected_token: str,
        decision: MappingDecision,
        event: MappingAuditEvent,
    ) -> bool: ...

    async def append_authorization_denial(
        self, *, tenant_id: UUID, event: MappingAuditEvent
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class SuggestionMetadata:
    """Minimized metadata-only provider input; contains no source rows/secrets."""

    schema_name: str
    object_name: str
    object_type: str
    field_name: str
    native_type: str
    nullable: bool
    schema_fingerprint: str


@dataclass(frozen=True, slots=True)
class SuggestionRequest:
    """Provider request with only explicitly allowlisted schema metadata."""

    metadata: SuggestionMetadata
    idempotency_key: str
    purpose: str
    destination_id: str
    max_candidates: int = 10


@dataclass(frozen=True, slots=True)
class SuggestionCandidate:
    """Untrusted candidate target plus safe provenance identifiers."""

    target_id: str
    suggestion_id: str


@dataclass(frozen=True, slots=True)
class SuggestionResponse:
    provider_id: str
    model_id: str
    template_version: str
    candidates: tuple[SuggestionCandidate, ...]


class MappingSuggestionProvider(Protocol):
    """Injected provider port; calls must cooperate with task cancellation.

    No provider or network implementation is included. Service cancellation
    revokes the reservation and cancels this call; implementations must stop
    promptly on cancellation and never commit independently.
    """

    async def suggest(self, request: SuggestionRequest) -> SuggestionResponse: ...


class MappingDecisionAuthorizer(Protocol):
    """Authoritative action check for one exact mapping resource tuple.

    This port must consult current server-side policy at decision commit. It
    receives the verified subject only through TenantScope; caller-supplied
    roles or owner/editor labels are never passed as authority. Whether an
    owner/editor label maps to an action is external policy, not this contract.
    """

    async def is_authorized(
        self,
        *,
        scope: TenantScope,
        action: MappingAction,
        source_id: str,
        source_revision: int,
        mapping_id: str,
        mapping_revision: int,
        target_id: str,
    ) -> bool: ...


class MappingSuggestionAuthorizer(Protocol):
    """Current `mapping.suggest` and metadata-export authorization."""

    async def is_authorized(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        object_id: str,
        field_id: str,
        purpose: str,
        destination_id: str,
        metadata_fingerprint: str,
    ) -> "SuggestionAuthorization": ...


@dataclass(frozen=True, slots=True)
class SuggestionAuthorization:
    """Trusted access result and exact non-sensitive export approval tuple."""

    allowed: bool
    approved_purpose: str | None
    approved_destination_id: str | None
    approved_metadata_fingerprint: str | None


_TARGET_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_SAFE_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_REASON_CODE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_FINGERPRINT = re.compile(r"^fp2_[a-f0-9]{64}$")
_OBJECT_ID = re.compile(r"^cat2_[a-f0-9]{64}$")
_FIELD_ID = re.compile(r"^fld1_[a-f0-9]{64}$")
_CREATE_FINGERPRINT = re.compile(r"^mcr1_[a-f0-9]{64}$")
_DECISION_TOKEN = re.compile(r"^mdt1_[a-f0-9]{64}$")
_MAX_SUGGESTION_ENVELOPE_BYTES = 8192
_SUGGESTION_PURPOSE = "mapping.suggestion.draft.v1"
_CREATE_RESERVATION_LEASE_SECONDS = 300
_SUGGESTION_TIMEOUT_SECONDS = 30
_PROVIDER_CANCEL_GRACE_SECONDS = 2


class MappingService:
    """Policy service for manual mappings and optional injected suggestions."""

    def __init__(
        self,
        *,
        catalog: CatalogFieldResolver,
        targets: MappingTargetAuthorizer,
        repository: MappingRepository,
        decision_authorizer: MappingDecisionAuthorizer,
        suggestion_provider: MappingSuggestionProvider | None = None,
        suggestion_authorizer: MappingSuggestionAuthorizer | None = None,
        suggestion_destination_id: str | None = None,
        suggestion_timeout_seconds: float = _SUGGESTION_TIMEOUT_SECONDS,
        suggestion_cancel_grace_seconds: float = _PROVIDER_CANCEL_GRACE_SECONDS,
        now=None,
    ) -> None:
        self._catalog = catalog
        self._targets = targets
        self._repository = repository
        self._decision_authorizer = decision_authorizer
        self._suggestion_provider = suggestion_provider
        self._suggestion_authorizer = suggestion_authorizer
        if suggestion_provider is not None and not _valid_ref(suggestion_destination_id):
            raise ValueError("suggestion destination must be explicitly configured")
        if (not isinstance(suggestion_timeout_seconds, (int, float))
            or not 0 < suggestion_timeout_seconds <= _SUGGESTION_TIMEOUT_SECONDS):
            raise ValueError("suggestion timeout must be positive and no more than 30 seconds")
        if (not isinstance(suggestion_cancel_grace_seconds, (int, float))
            or not 0 < suggestion_cancel_grace_seconds <= _PROVIDER_CANCEL_GRACE_SECONDS):
            raise ValueError("provider cancel grace must be positive and no more than 2 seconds")
        self._suggestion_destination_id = suggestion_destination_id
        self._suggestion_timeout_seconds = suggestion_timeout_seconds
        self._suggestion_cancel_grace_seconds = suggestion_cancel_grace_seconds
        self._now = now or (lambda: datetime.now(timezone.utc))

    async def create_manual_draft(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        object_id: str,
        field_id: str,
        schema_fingerprint: str,
        target_id: str,
        request_id: str,
    ) -> MappingRevision:
        _require_request_id(request_id)
        binding = await self._resolve_binding(
            scope=scope, source_id=source_id, source_revision=source_revision,
            object_id=object_id, field_id=field_id, schema_fingerprint=schema_fingerprint,
        )
        await self._require_target(scope=scope, target_id=target_id)
        request_fingerprint = _request_fingerprint(
            "manual-mapping-v1",
            str(scope.tenant_id),
            source_id,
            source_revision,
            object_id,
            field_id,
            schema_fingerprint,
            target_id,
        )
        reservation = await self._reserve_create_request(
            scope=scope,
            source_id=source_id,
            request_id=request_id,
            request_fingerprint=request_fingerprint,
        )
        if reservation.state is CreateReservationState.COMPLETED:
            revisions = reservation.receipt.revisions
            if len(revisions) != 1 or not _matches_revision(
                revisions[0], binding=binding, target_id=target_id,
                method=MappingMethod.MANUAL, state=MappingState.DRAFT,
                created_by=scope.subject,
            ):
                raise MappingServiceError(MappingErrorCode.CONFLICT)
            return revisions[0]
        revision = self._new_revision(
            binding=binding, scope=scope, target_id=target_id,
            method=MappingMethod.MANUAL, state=MappingState.DRAFT,
        )
        event = self._audit(revision, scope.subject, "created", request_id)
        try:
            created = await self._create_many_with_audit(
                revisions=(revision,), events=(event,), reservation=reservation,
            )
        except Exception:
            await self._fence_create_request(reservation, reason_code="create_outcome_unknown")
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if created is None or len(created) != 1 or not _matches_revision(
            created[0], binding=binding, target_id=target_id,
            method=MappingMethod.MANUAL, state=MappingState.DRAFT,
            created_by=scope.subject,
        ):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.CONFLICT)
        return created[0]

    async def create_suggestion_drafts(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        object_id: str,
        field_id: str,
        schema_fingerprint: str,
        request_id: str,
    ) -> tuple[MappingRevision, ...]:
        if self._suggestion_provider is None:
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED)
        _require_request_id(request_id)
        binding = await self._resolve_binding(
            scope=scope, source_id=source_id, source_revision=source_revision,
            object_id=object_id, field_id=field_id, schema_fingerprint=schema_fingerprint,
        )
        try:
            metadata = _suggestion_metadata_from_binding(binding)
        except ValueError:
            await self._audit_suggestion_denial(
                scope=scope, binding=binding, request_id=request_id,
                reason_code="catalog_metadata_invalid",
            )
            raise MappingServiceError(MappingErrorCode.INVALID) from None
        metadata_fingerprint = _suggestion_input_fingerprint(metadata)
        try:
            envelope_size = _suggestion_envelope_size(
                metadata, destination_id=self._suggestion_destination_id,
                purpose=_SUGGESTION_PURPOSE, idempotency_key=request_id,
            )
        except (TypeError, ValueError):
            await self._audit_suggestion_denial(
                scope=scope, binding=binding, request_id=request_id,
                reason_code="metadata_envelope_invalid",
            )
            raise MappingServiceError(MappingErrorCode.INVALID) from None
        if self._suggestion_authorizer is None:
            await self._audit_suggestion_denial(
                scope=scope,
                binding=binding,
                request_id=request_id,
                reason_code="authorizer_unavailable",
            )
            raise MappingServiceError(MappingErrorCode.DENIED)
        try:
            suggestion_authorization = await self._suggestion_authorizer.is_authorized(
                scope=scope,
                source_id=source_id,
                source_revision=source_revision,
                object_id=object_id,
                field_id=field_id,
                purpose=_SUGGESTION_PURPOSE,
                destination_id=self._suggestion_destination_id,
                metadata_fingerprint=metadata_fingerprint,
            )
        except Exception:
            suggestion_authorization = None
        if (
            not isinstance(suggestion_authorization, SuggestionAuthorization)
            or suggestion_authorization.allowed is not True
            or suggestion_authorization.approved_purpose != _SUGGESTION_PURPOSE
            or suggestion_authorization.approved_destination_id != self._suggestion_destination_id
            or suggestion_authorization.approved_metadata_fingerprint != metadata_fingerprint
        ):
            await self._audit_suggestion_denial(
                scope=scope,
                binding=binding,
                request_id=request_id,
                reason_code=(
                    "metadata_export_not_approved"
                    if isinstance(suggestion_authorization, SuggestionAuthorization)
                    and suggestion_authorization.allowed is True
                    else "action_not_authorized"
                ),
            )
            raise MappingServiceError(MappingErrorCode.DENIED)
        request = SuggestionRequest(
            metadata=metadata,
            idempotency_key=request_id,
            purpose=_SUGGESTION_PURPOSE,
            destination_id=self._suggestion_destination_id,
        )
        request_fingerprint = _suggestion_request_fingerprint(
            tenant_id=scope.tenant_id,
            source_id=source_id,
            source_revision=source_revision,
            object_id=object_id,
            field_id=field_id,
            metadata=request.metadata,
            destination_id=request.destination_id,
            purpose=request.purpose,
        )
        if _suggestion_envelope_size(
            request.metadata, destination_id=request.destination_id,
            purpose=request.purpose, idempotency_key=request.idempotency_key,
        ) != envelope_size:
            raise MappingServiceError(MappingErrorCode.INVALID)
        reservation = await self._reserve_create_request(
            scope=scope,
            source_id=source_id,
            request_id=request_id,
            request_fingerprint=request_fingerprint,
        )
        if reservation.state is CreateReservationState.COMPLETED:
            revisions = reservation.receipt.revisions
            if any(
                not _matches_revision(
                    row, binding=binding, target_id=row.target_id,
                    method=MappingMethod.AI_SUGGESTED, state=MappingState.SUGGESTED,
                    created_by=scope.subject,
                )
                or not _valid_ref(row.provider_id) or not _valid_ref(row.model_id)
                or not _valid_ref(row.suggestion_id)
                or not _valid_ref(row.template_version)
                or row.input_fingerprint != metadata_fingerprint
                for row in revisions
            ):
                raise MappingServiceError(MappingErrorCode.CONFLICT)
            if (len({row.mapping_id for row in revisions}) != len(revisions)
                or len({row.target_id for row in revisions}) != len(revisions)
                or len({row.suggestion_id for row in revisions}) != len(revisions)):
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
            for row in revisions:
                await self._require_target(scope=scope, target_id=row.target_id)
            return revisions
        try:
            provider_task = asyncio.ensure_future(self._suggestion_provider.suggest(request))
        except Exception:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED) from None
        try:
            done, _ = await asyncio.wait(
                {provider_task}, timeout=self._suggestion_timeout_seconds
            )
        except asyncio.CancelledError:
            cleanup = asyncio.create_task(
                self._stop_provider_and_reservation(provider_task, reservation)
            )
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    continue
            cleanup.result()
            raise
        if provider_task not in done:
            await self._stop_provider_and_reservation(provider_task, reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED)
        try:
            response = provider_task.result()
        except asyncio.CancelledError:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED) from None
        except Exception:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.PROVIDER_FAILED) from None
        if not isinstance(response, SuggestionResponse):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        if not _valid_ref(response.provider_id) or not _valid_ref(response.model_id) or not _valid_ref(response.template_version):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        if not isinstance(response.candidates, tuple) or len(response.candidates) > request.max_candidates:
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        if not response.candidates:
            event = MappingAuditEvent(
                tenant_id=scope.tenant_id,
                source_id=source_id,
                source_revision=source_revision,
                mapping_id=None,
                revision=None,
                target_id=None,
                actor_subject=scope.subject,
                action="mapping.suggest",
                outcome="no_candidates",
                request_id=request_id,
                schema_fingerprint=binding.schema_fingerprint,
                occurred_at=self._now(),
            )
            try:
                created = await self._create_many_with_audit(
                    revisions=(), events=(event,), reservation=reservation,
                )
            except Exception:
                await self._fence_create_request(reservation, reason_code="create_outcome_unknown")
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
            if created != ():
                await self._release_create_request(reservation)
                raise MappingServiceError(MappingErrorCode.CONFLICT)
            return created
        if any(not isinstance(candidate, SuggestionCandidate) for candidate in response.candidates):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        target_ids = [candidate.target_id for candidate in response.candidates]
        suggestion_ids = [candidate.suggestion_id for candidate in response.candidates]
        if (any(not _valid_ref(value) for value in target_ids + suggestion_ids)
            or len(target_ids) != len(set(target_ids))
            or len(suggestion_ids) != len(set(suggestion_ids))):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.INVALID)
        try:
            for candidate in response.candidates:
                await self._require_target(scope=scope, target_id=candidate.target_id)
        except BaseException:
            await asyncio.shield(self._release_create_request(reservation))
            raise
        input_fingerprint = _suggestion_input_fingerprint(request.metadata)
        revisions = tuple(
            self._new_revision(
                binding=binding,
                scope=scope,
                target_id=candidate.target_id,
                method=MappingMethod.AI_SUGGESTED,
                state=MappingState.SUGGESTED,
                provider_id=response.provider_id,
                model_id=response.model_id,
                template_version=response.template_version,
                suggestion_id=candidate.suggestion_id,
                input_fingerprint=input_fingerprint,
            )
            for candidate in response.candidates
        )
        events = tuple(self._audit(row, scope.subject, "suggested", request_id) for row in revisions)
        try:
            created = await self._create_many_with_audit(
                revisions=revisions,
                events=events,
                reservation=reservation,
            )
        except Exception:
            await self._fence_create_request(reservation, reason_code="create_outcome_unknown")
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if (
            created is None
            or len(created) != len(revisions)
            or any(
                not _matches_revision(
                    created_row, binding=binding, target_id=expected.target_id,
                    method=MappingMethod.AI_SUGGESTED, state=MappingState.SUGGESTED,
                    created_by=scope.subject,
                )
                or created_row.suggestion_id != expected.suggestion_id
                or created_row.provider_id != response.provider_id
                or created_row.model_id != response.model_id
                or created_row.template_version != response.template_version
                or created_row.input_fingerprint != input_fingerprint
                for created_row, expected in zip(created, revisions, strict=True)
            )
            or len({row.suggestion_id for row in created}) != len(created)
        ):
            await self._release_create_request(reservation)
            raise MappingServiceError(MappingErrorCode.CONFLICT)
        return created

    async def revise_manual(
        self,
        *,
        scope: TenantScope,
        mapping_id: str,
        expected_revision: int,
        source_revision: int,
        object_id: str,
        field_id: str,
        schema_fingerprint: str,
        target_id: str,
        request_id: str,
    ) -> MappingRevision:
        _require_request_id(request_id)
        current = await self._get_latest(scope=scope, mapping_id=mapping_id)
        if current.revision.revision != expected_revision:
            raise MappingServiceError(MappingErrorCode.CONFLICT)
        binding = await self._resolve_binding(
            scope=scope, source_id=current.revision.source_id, source_revision=source_revision,
            object_id=object_id, field_id=field_id, schema_fingerprint=schema_fingerprint,
        )
        await self._require_target(scope=scope, target_id=target_id)
        child = replace(
            current.revision,
            source_revision=binding.source_revision,
            object_id=binding.object_id,
            field_id=binding.field_id,
            schema_fingerprint=binding.schema_fingerprint,
            target_id=target_id,
            method=MappingMethod.MANUAL,
            revision=expected_revision + 1,
            parent_revision=expected_revision,
            created_by=scope.subject,
            created_at=self._now(),
            initial_state=MappingState.DRAFT,
            provider_id=None,
            model_id=None,
            template_version=None,
            input_fingerprint=None,
            suggestion_id=None,
        )
        events = (
            self._audit(
                current.revision,
                scope.subject,
                "superseded",
                request_id,
                outcome=MappingState.SUPERSEDED.value,
            ),
            self._audit(child, scope.subject, "revised", request_id),
        )
        try:
            created = await self._repository.create_child_with_audit(
                tenant_id=scope.tenant_id,
                mapping_id=mapping_id,
                expected_revision=expected_revision,
                revision=child,
                events=events,
            )
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if not created:
            raise MappingServiceError(MappingErrorCode.CONFLICT)
        return child

    async def decide(
        self,
        *,
        scope: TenantScope,
        mapping_id: str,
        expected_revision: int,
        expected_decision_token: str,
        action: MappingAction,
        request_id: str,
        reason_code: str | None = None,
    ) -> MappingDecision:
        _require_request_id(request_id)
        if not isinstance(expected_decision_token, str) or not re.fullmatch(
            r"^mdt1_[a-f0-9]{64}$", expected_decision_token
        ):
            raise MappingServiceError(MappingErrorCode.INVALID)
        current = await self._get_latest(scope=scope, mapping_id=mapping_id)
        revision = current.revision
        if revision.revision != expected_revision:
            raise MappingServiceError(MappingErrorCode.CONFLICT)
        if not isinstance(action, MappingAction):
            raise MappingServiceError(MappingErrorCode.INVALID)
        if reason_code is not None and (
            not isinstance(reason_code, str) or not _REASON_CODE.fullmatch(reason_code)
        ):
            raise MappingServiceError(MappingErrorCode.INVALID)
        idempotent_retry = (
            current.latest_decision is not None
            and current.latest_decision.expected_token == expected_decision_token
            and current.latest_decision.action is action
            and current.latest_decision.reason_code == (
                reason_code if action is MappingAction.REJECT else None
            )
            and current.latest_decision.resulting_state is current.state
        )
        if not idempotent_retry:
            if current.state not in (MappingState.DRAFT, MappingState.SUGGESTED):
                raise MappingServiceError(MappingErrorCode.CONFLICT)
            if current.decision_token != expected_decision_token:
                raise MappingServiceError(MappingErrorCode.CONFLICT)
        await self._resolve_binding(
            scope=scope,
            source_id=revision.source_id,
            source_revision=revision.source_revision,
            object_id=revision.object_id,
            field_id=revision.field_id,
            schema_fingerprint=revision.schema_fingerprint,
        )
        await self._require_target(scope=scope, target_id=revision.target_id)
        # This current, exact tuple check is deliberately adjacent to the CAS
        # repository call. Durable composition that makes it atomic with DB
        # commit remains an open W02 DEBT-01 production responsibility.
        try:
            authorized = await self._decision_authorizer.is_authorized(
                scope=scope,
                action=action,
                source_id=revision.source_id,
                source_revision=revision.source_revision,
                mapping_id=revision.mapping_id,
                mapping_revision=revision.revision,
                target_id=revision.target_id,
            )
        except Exception:
            authorized = False
        if authorized is not True:
            denied_event = self._audit(
                revision, scope.subject, action.value, request_id,
                outcome="denied", reason_code="action_not_authorized",
                expected_token=expected_decision_token,
            )
            try:
                await self._repository.append_authorization_denial(
                    tenant_id=scope.tenant_id, event=denied_event
                )
            except Exception:
                # Keep the public denial stable if denial telemetry fails.
                pass
            raise MappingServiceError(MappingErrorCode.DENIED)
        if idempotent_retry:
            return current.latest_decision
        state = MappingState.APPROVED if action is MappingAction.APPROVE else MappingState.REJECTED
        decision = MappingDecision(
            mapping_id=revision.mapping_id,
            tenant_id=scope.tenant_id,
            source_id=revision.source_id,
            source_revision=revision.source_revision,
            revision=revision.revision,
            target_id=revision.target_id,
            action=action,
            resulting_state=state,
            expected_token=expected_decision_token,
            actor_subject=scope.subject,
            occurred_at=self._now(),
            request_id=request_id,
            reason_code=reason_code if action is MappingAction.REJECT else None,
        )
        event = self._audit(
            revision,
            scope.subject,
            action.value,
            request_id,
            outcome=state.value,
            reason_code=decision.reason_code,
            expected_token=expected_decision_token,
        )
        try:
            decided = await self._repository.decide_with_audit(
                tenant_id=scope.tenant_id,
                mapping_id=mapping_id,
                expected_revision=expected_revision,
                expected_state=current.state,
                expected_token=expected_decision_token,
                decision=decision,
                event=event,
            )
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if not decided:
            raise MappingServiceError(MappingErrorCode.CONFLICT)
        return decision

    async def list_mappings(
        self, *, scope: TenantScope, limit: int = 100
    ) -> tuple[MappingSnapshot, ...]:
        if not isinstance(scope, TenantScope) or not scope.subject:
            raise MappingServiceError(MappingErrorCode.DENIED)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise MappingServiceError(MappingErrorCode.INVALID)
        try:
            rows = await self._repository.list_latest(tenant_id=scope.tenant_id, limit=limit)
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if (
            not isinstance(rows, tuple)
            or len(rows) > limit
            or any(not isinstance(row, MappingSnapshot) for row in rows)
            or any(not isinstance(row.revision, MappingRevision) for row in rows)
            or any(not isinstance(row.state, MappingState) for row in rows)
            or any(not _valid_initial_state(row.revision.method, row.revision.initial_state)
                   for row in rows)
            or any(row.revision.tenant_id != scope.tenant_id for row in rows)
            or any(not _valid_ref(row.revision.mapping_id) for row in rows)
            or len({row.revision.mapping_id for row in rows}) != len(rows)
            or tuple(row.revision.mapping_id for row in rows)
            != tuple(sorted(row.revision.mapping_id for row in rows))
        ):
            raise MappingServiceError(MappingErrorCode.DENIED)
        return rows

    async def history(
        self, *, scope: TenantScope, mapping_id: str
    ) -> tuple[MappingRevision, ...]:
        if not isinstance(scope, TenantScope) or not scope.subject or not _valid_ref(mapping_id):
            raise MappingServiceError(MappingErrorCode.INVALID)
        try:
            rows = await self._repository.get_history(
                tenant_id=scope.tenant_id, mapping_id=mapping_id
            )
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if rows is None:
            raise MappingServiceError(MappingErrorCode.NOT_FOUND)
        if (
            not isinstance(rows, tuple)
            or not rows
            or any(not isinstance(row, MappingRevision) for row in rows)
            or any(row.tenant_id != scope.tenant_id or row.mapping_id != mapping_id for row in rows)
            or any(not isinstance(row.revision, int) or row.revision < 1 for row in rows)
            or tuple(row.revision for row in rows) != tuple(range(1, len(rows) + 1))
            or any(row.source_id != rows[0].source_id for row in rows)
            or any(not isinstance(row.source_revision, int) or row.source_revision < 1
                   or not _valid_ref(row.source_id) for row in rows)
            or any(not isinstance(row.method, MappingMethod) for row in rows)
            or any(not isinstance(row.initial_state, MappingState) for row in rows)
            or any(not _valid_initial_state(row.method, row.initial_state) for row in rows)
            or any(not _valid_ref(row.target_id) for row in rows)
            or any(not isinstance(row.object_id, str) or not _OBJECT_ID.fullmatch(row.object_id) for row in rows)
            or any(not isinstance(row.field_id, str) or not _FIELD_ID.fullmatch(row.field_id) for row in rows)
            or any(not isinstance(row.schema_fingerprint, str) or not _FINGERPRINT.fullmatch(row.schema_fingerprint) for row in rows)
            or any(row.parent_revision != (None if index == 0 else index)
                   for index, row in enumerate(rows))
        ):
            raise MappingServiceError(MappingErrorCode.NOT_FOUND)
        return rows

    async def get(self, *, scope: TenantScope, mapping_id: str) -> MappingSnapshot:
        return await self._get_latest(scope=scope, mapping_id=mapping_id)

    async def _resolve_binding(
        self,
        *,
        scope: TenantScope,
        source_id: str,
        source_revision: int,
        object_id: str,
        field_id: str,
        schema_fingerprint: str,
    ) -> CatalogFieldBinding:
        if (
            not isinstance(scope, TenantScope)
            or not scope.subject
            or type(source_revision) is not int
            or source_revision < 1
            or not _valid_ref(source_id)
            or not isinstance(object_id, str)
            or not _OBJECT_ID.fullmatch(object_id)
            or not isinstance(field_id, str)
            or not _FIELD_ID.fullmatch(field_id)
            or not isinstance(schema_fingerprint, str)
            or not _FINGERPRINT.fullmatch(schema_fingerprint)
        ):
            raise MappingServiceError(MappingErrorCode.INVALID)
        try:
            binding = await self._catalog.resolve_field(
                scope=scope,
                source_id=source_id,
                source_revision=source_revision,
                object_id=object_id,
                field_id=field_id,
            )
        except Exception:
            raise MappingServiceError(MappingErrorCode.DENIED) from None
        if binding is None:
            raise MappingServiceError(MappingErrorCode.NOT_FOUND)
        if not isinstance(binding, CatalogFieldBinding):
            raise MappingServiceError(MappingErrorCode.INVALID)
        if (
            binding.tenant_id != scope.tenant_id
            or binding.source_id != source_id
            or binding.source_revision != source_revision
            or binding.object_id != object_id
            or binding.field_id != field_id
        ):
            raise MappingServiceError(MappingErrorCode.DENIED)
        if (
            not _OBJECT_ID.fullmatch(binding.object_id)
            or not _FIELD_ID.fullmatch(binding.field_id)
            or not _FINGERPRINT.fullmatch(binding.schema_fingerprint)
            or not all(
                isinstance(value, str) and 1 <= len(value) <= 256
                for value in (
                    binding.schema_name,
                    binding.object_name,
                    binding.object_type,
                    binding.field_name,
                    binding.native_type,
                )
            )
            or type(binding.nullable) is not bool
        ):
            raise MappingServiceError(MappingErrorCode.INVALID)
        if binding.schema_fingerprint != schema_fingerprint:
            raise MappingServiceError(MappingErrorCode.STALE)
        return binding

    async def _require_target(self, *, scope: TenantScope, target_id: str) -> None:
        if not isinstance(target_id, str) or not _TARGET_ID.fullmatch(target_id):
            raise MappingServiceError(MappingErrorCode.TARGET_INVALID)
        try:
            allowed = await self._targets.is_target_authorized(scope=scope, target_id=target_id)
        except Exception:
            allowed = False
        if allowed is not True:
            raise MappingServiceError(MappingErrorCode.TARGET_INVALID)

    async def _get_latest(self, *, scope: TenantScope, mapping_id: str) -> MappingSnapshot:
        if not isinstance(scope, TenantScope) or not scope.subject or not _valid_ref(mapping_id):
            raise MappingServiceError(MappingErrorCode.INVALID)
        try:
            current = await self._repository.get_latest(
                tenant_id=scope.tenant_id, mapping_id=mapping_id
            )
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if current is None:
            raise MappingServiceError(MappingErrorCode.NOT_FOUND)
        if (not isinstance(current, MappingSnapshot)
            or not isinstance(current.revision, MappingRevision)
            or not isinstance(current.state, MappingState)
            or (current.latest_decision is not None
                and not isinstance(current.latest_decision, MappingDecision))):
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
        revision = current.revision
        if revision.tenant_id != scope.tenant_id:
            raise MappingServiceError(MappingErrorCode.NOT_FOUND)
        if revision.mapping_id != mapping_id:
            raise MappingServiceError(MappingErrorCode.NOT_FOUND)
        if (not _valid_ref(revision.source_id)
            or not isinstance(revision.source_revision, int) or revision.source_revision < 1
            or not isinstance(revision.object_id, str) or not _OBJECT_ID.fullmatch(revision.object_id)
            or not isinstance(revision.field_id, str) or not _FIELD_ID.fullmatch(revision.field_id)
            or not isinstance(revision.schema_fingerprint, str)
            or not _FINGERPRINT.fullmatch(revision.schema_fingerprint)
            or not _valid_ref(revision.target_id)
            or not isinstance(revision.revision, int) or revision.revision < 1
            or not isinstance(revision.method, MappingMethod)
            or not isinstance(revision.initial_state, MappingState)
            or not _valid_initial_state(revision.method, revision.initial_state)
            or not _valid_ref(revision.created_by)
            or not isinstance(revision.created_at, datetime)):
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
        decision = current.latest_decision
        if decision is None:
            if current.state is not revision.initial_state:
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
        elif (decision.tenant_id != revision.tenant_id
            or decision.source_id != revision.source_id
            or decision.source_revision != revision.source_revision
            or decision.mapping_id != revision.mapping_id
            or decision.revision != revision.revision
            or decision.target_id != revision.target_id
            or decision.resulting_state is not current.state
            or not isinstance(decision.action, MappingAction)
            or not isinstance(decision.expected_token, str)
            or not _DECISION_TOKEN.fullmatch(decision.expected_token)
            or not _valid_ref(decision.actor_subject)
            or not _valid_ref(decision.request_id)
            or (decision.action is MappingAction.APPROVE
                and current.state is not MappingState.APPROVED)
            or (decision.action is MappingAction.REJECT
                and current.state is not MappingState.REJECTED)):
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
        return current

    async def _reserve_create_request(
        self, *, scope: TenantScope, source_id: str, request_id: str,
        request_fingerprint: str,
    ) -> MappingCreateReservation:
        try:
            reserve_task = asyncio.ensure_future(self._repository.reserve_create_request(
                tenant_id=scope.tenant_id,
                source_id=source_id,
                request_id=request_id,
                request_fingerprint=request_fingerprint,
                lease_seconds=_CREATE_RESERVATION_LEASE_SECONDS,
            ))
            try:
                reservation = await asyncio.shield(reserve_task)
            except asyncio.CancelledError:
                while not reserve_task.done():
                    try:
                        await asyncio.shield(reserve_task)
                    except asyncio.CancelledError:
                        continue
                    except Exception:
                        break
                if not reserve_task.cancelled():
                    try:
                        acquired = reserve_task.result()
                    except Exception:
                        acquired = None
                    if (isinstance(acquired, MappingCreateReservation)
                        and acquired.state is CreateReservationState.ACQUIRED):
                        await _await_cleanup(
                            self._repository.release_create_reservation(
                                reservation=acquired
                            )
                        )
                raise
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None
        if (not isinstance(reservation, MappingCreateReservation)
            or reservation.tenant_id != scope.tenant_id
            or reservation.source_id != source_id
            or reservation.request_id != request_id
            or reservation.request_fingerprint != request_fingerprint):
            raise MappingServiceError(MappingErrorCode.DENIED)
        if reservation.state is CreateReservationState.ACQUIRED:
            now = self._now()
            expiry = reservation.lease_expires_at
            if (not _valid_ref(reservation.reservation_token)
                or not isinstance(now, datetime)
                or now.tzinfo is None or now.utcoffset() != timedelta(0)
                or not isinstance(expiry, datetime)
                or expiry.tzinfo is None or expiry.utcoffset() != timedelta(0)
                or expiry <= now
                or expiry > now + timedelta(seconds=_CREATE_RESERVATION_LEASE_SECONDS)):
                # A malformed lease cannot authorize work. When the repository
                # returned a valid owner token, release that exact claim so a
                # bad expiry does not strand the idempotency key indefinitely.
                if _valid_ref(reservation.reservation_token):
                    await self._release_create_request(reservation)
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
            return reservation
        if reservation.state is CreateReservationState.COMPLETED:
            receipt = reservation.receipt
            if (not isinstance(receipt, MappingCreateReceipt)
                or receipt.tenant_id != scope.tenant_id
                or receipt.source_id != source_id
                or receipt.request_id != request_id
                or receipt.request_fingerprint != request_fingerprint
                or not isinstance(receipt.revisions, tuple)
                or any(not isinstance(row, MappingRevision)
                       or row.tenant_id != scope.tenant_id or row.source_id != source_id
                       for row in receipt.revisions)):
                raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)
            return reservation
        if reservation.state in (
            CreateReservationState.IN_PROGRESS,
            CreateReservationState.FENCED,
            CreateReservationState.CONFLICT,
        ):
            raise MappingServiceError(MappingErrorCode.CONFLICT)
        raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED)

    async def _release_create_request(self, reservation: MappingCreateReservation) -> None:
        try:
            await _await_cleanup(
                self._repository.release_create_reservation(reservation=reservation)
            )
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None

    async def _fence_create_request(
        self, reservation: MappingCreateReservation, *, reason_code: str
    ) -> None:
        try:
            await _await_cleanup(
                self._repository.fence_create_reservation(
                    reservation=reservation, reason_code=reason_code
                )
            )
        except Exception:
            # Keep the claim held if fencing cannot be confirmed.
            pass

    async def _create_many_with_audit(
        self,
        *,
        revisions: tuple[MappingRevision, ...],
        events: tuple[MappingAuditEvent, ...],
        reservation: MappingCreateReservation,
    ) -> tuple[MappingRevision, ...] | None:
        """Settle the atomic create receipt before propagating cancellation."""
        commit = asyncio.ensure_future(self._repository.create_many_with_audit(
            revisions=revisions, events=events, reservation=reservation
        ))
        try:
            return await asyncio.shield(commit)
        except asyncio.CancelledError:
            while not commit.done():
                try:
                    await asyncio.shield(commit)
                except asyncio.CancelledError:
                    continue
                except Exception:
                    break
            if commit.cancelled():
                await asyncio.shield(self._fence_create_request(
                    reservation, reason_code="create_cancel_outcome_unknown"
                ))
            else:
                try:
                    result = commit.result()
                except Exception:
                    await asyncio.shield(self._fence_create_request(
                        reservation, reason_code="create_cancel_outcome_unknown"
                    ))
                else:
                    if result is None:
                        await asyncio.shield(self._release_create_request(reservation))
            raise

    async def _stop_provider_and_reservation(
        self,
        provider_task: asyncio.Future,
        reservation: MappingCreateReservation,
    ) -> None:
        provider_task.cancel()
        interrupted = False
        try:
            done, _ = await asyncio.wait(
                {provider_task}, timeout=self._suggestion_cancel_grace_seconds
            )
        except asyncio.CancelledError:
            done = set()
            interrupted = True
        if provider_task in done:
            _consume_task_result(provider_task)
            await self._release_create_request(reservation)
        else:
            await self._fence_create_request(
                reservation, reason_code="provider_cancel_unconfirmed"
            )
            provider_task.add_done_callback(_consume_task_result)
        if interrupted:
            raise asyncio.CancelledError

    async def _audit_suggestion_denial(
        self,
        *,
        scope: TenantScope,
        binding: CatalogFieldBinding,
        request_id: str,
        reason_code: str,
    ) -> None:
        event = MappingAuditEvent(
            tenant_id=scope.tenant_id,
            source_id=binding.source_id,
            source_revision=binding.source_revision,
            mapping_id=None,
            revision=None,
            target_id=None,
            actor_subject=scope.subject,
            action="mapping.suggest",
            outcome="denied",
            request_id=request_id,
            schema_fingerprint=binding.schema_fingerprint,
            occurred_at=self._now(),
            reason_code=reason_code,
        )
        try:
            await self._repository.append_authorization_denial(
                tenant_id=scope.tenant_id,
                event=event,
            )
        except Exception:
            raise MappingServiceError(MappingErrorCode.PERSISTENCE_FAILED) from None

    def _new_revision(
        self,
        *,
        binding: CatalogFieldBinding,
        scope: TenantScope,
        target_id: str,
        method: MappingMethod,
        state: MappingState,
        provider_id: str | None = None,
        model_id: str | None = None,
        template_version: str | None = None,
        suggestion_id: str | None = None,
        input_fingerprint: str | None = None,
    ) -> MappingRevision:
        return MappingRevision(
            mapping_id=str(uuid4()),
            tenant_id=scope.tenant_id,
            source_id=binding.source_id,
            source_revision=binding.source_revision,
            object_id=binding.object_id,
            field_id=binding.field_id,
            schema_fingerprint=binding.schema_fingerprint,
            target_id=target_id,
            method=method,
            revision=1,
            parent_revision=None,
            created_by=scope.subject,
            created_at=self._now(),
            initial_state=state,
            provider_id=provider_id,
            model_id=model_id,
            template_version=template_version,
            input_fingerprint=input_fingerprint,
            suggestion_id=suggestion_id,
        )

    def _audit(
        self,
        revision: MappingRevision,
        actor_subject: str,
        action: str,
        request_id: str,
        *,
        outcome: str = "success",
        expected_token: str | None = None,
        reason_code: str | None = None,
    ) -> MappingAuditEvent:
        return MappingAuditEvent(
            tenant_id=revision.tenant_id,
            source_id=revision.source_id,
            source_revision=revision.source_revision,
            mapping_id=revision.mapping_id,
            revision=revision.revision,
            target_id=revision.target_id,
            actor_subject=actor_subject,
            action=action,
            outcome=outcome,
            request_id=request_id,
            schema_fingerprint=revision.schema_fingerprint,
            occurred_at=self._now(),
            expected_token=expected_token,
            reason_code=reason_code,
        )


def _valid_ref(value: str) -> bool:
    return isinstance(value, str) and _SAFE_REF.fullmatch(value) is not None


def _consume_task_result(task: asyncio.Future) -> None:
    if task.cancelled():
        return
    try:
        task.exception()
    except asyncio.CancelledError:
        pass


async def _await_cleanup(awaitable):
    """Finish owner-token cleanup even if the caller is cancelled again."""
    task = asyncio.ensure_future(awaitable)
    interrupted = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            if task.cancelled():
                break
            interrupted = True
        except Exception:
            break
    result = task.result()
    if interrupted:
        raise asyncio.CancelledError
    return result


def _matches_revision(
    row: MappingRevision,
    *,
    binding: CatalogFieldBinding,
    target_id: str,
    method: MappingMethod,
    state: MappingState,
    created_by: str,
) -> bool:
    return (
        isinstance(row, MappingRevision)
        and _valid_ref(row.mapping_id)
        and row.tenant_id == binding.tenant_id
        and row.source_id == binding.source_id
        and row.source_revision == binding.source_revision
        and row.object_id == binding.object_id
        and row.field_id == binding.field_id
        and row.schema_fingerprint == binding.schema_fingerprint
        and row.target_id == target_id
        and row.method is method
        and row.initial_state is state
        and row.revision == 1
        and row.parent_revision is None
        and row.created_by == created_by
        and _valid_initial_state(row.method, row.initial_state)
        and isinstance(row.created_at, datetime)
    )


def _valid_initial_state(method: MappingMethod, state: MappingState) -> bool:
    return ((method is MappingMethod.MANUAL and state is MappingState.DRAFT)
            or (method is MappingMethod.AI_SUGGESTED and state is MappingState.SUGGESTED))


def _require_request_id(request_id: str) -> None:
    if not _valid_ref(request_id):
        raise MappingServiceError(MappingErrorCode.INVALID)


def _suggestion_input_fingerprint(metadata: SuggestionMetadata) -> str:
    material = json.dumps(
        [
            "mapping-suggestion-input-v1",
            metadata.schema_name,
            metadata.object_name,
            metadata.object_type,
            metadata.field_name,
            metadata.native_type,
            metadata.nullable,
            metadata.schema_fingerprint,
        ],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return "sfp1_" + sha256(material).hexdigest()


def _suggestion_metadata_from_binding(binding: CatalogFieldBinding) -> SuggestionMetadata:
    """Build provider metadata only from a validated current catalog binding."""
    allowed_object_types = {
        CatalogObjectType.TABLE.value,
        CatalogObjectType.VIEW.value,
        CatalogObjectType.MATERIALIZED_VIEW.value,
        CatalogObjectType.FOREIGN_TABLE.value,
    }
    if (
        not isinstance(binding.schema_name, str) or not 1 <= len(binding.schema_name) <= 128
        or not isinstance(binding.object_name, str) or not 1 <= len(binding.object_name) <= 128
        or binding.object_type not in allowed_object_types
        or not isinstance(binding.field_name, str) or not 1 <= len(binding.field_name) <= 128
        or not isinstance(binding.native_type, str) or not 1 <= len(binding.native_type) <= 256
        or type(binding.nullable) is not bool
        or not isinstance(binding.schema_fingerprint, str)
        or not _FINGERPRINT.fullmatch(binding.schema_fingerprint)
    ):
        raise ValueError("catalog metadata is not valid for suggestion")
    return SuggestionMetadata(
        schema_name=binding.schema_name,
        object_name=binding.object_name,
        object_type=binding.object_type,
        field_name=binding.field_name,
        native_type=binding.native_type,
        nullable=binding.nullable,
        schema_fingerprint=binding.schema_fingerprint,
    )


def _request_fingerprint(*values: object) -> str:
    material = json.dumps(
        ["mapping-create-request-v1", *values],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return "mcr1_" + sha256(material).hexdigest()


def _suggestion_request_fingerprint(
    *,
    tenant_id: UUID,
    source_id: str,
    source_revision: int,
    object_id: str,
    field_id: str,
    metadata: SuggestionMetadata,
    destination_id: str,
    purpose: str,
) -> str:
    return _request_fingerprint(
        "suggestion",
        str(tenant_id),
        source_id,
        source_revision,
        object_id,
        field_id,
        _suggestion_input_fingerprint(metadata),
        destination_id,
        purpose,
    )


def _suggestion_envelope_size(
    metadata: SuggestionMetadata, *, destination_id: str, purpose: str,
    idempotency_key: str,
) -> int:
    strings = (metadata.schema_name, metadata.object_name, metadata.object_type,
               metadata.field_name, metadata.native_type, metadata.schema_fingerprint,
               destination_id, purpose, idempotency_key)
    if any(not isinstance(value, str) or len(value) > 256 for value in strings):
        raise ValueError("suggestion metadata field exceeds limit")
    envelope = json.dumps(
        {"metadata": {
            "schema_name": metadata.schema_name,
            "object_name": metadata.object_name,
            "object_type": metadata.object_type,
            "field_name": metadata.field_name,
            "native_type": metadata.native_type,
            "nullable": metadata.nullable,
            "schema_fingerprint": metadata.schema_fingerprint,
        }, "purpose": purpose, "destination_id": destination_id,
          "idempotency_key": idempotency_key,
          "max_candidates": 10},
        ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    if len(envelope) > _MAX_SUGGESTION_ENVELOPE_BYTES:
        raise ValueError("suggestion metadata envelope exceeds byte cap")
    return len(envelope)
