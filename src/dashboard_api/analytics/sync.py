"""Engine-neutral incremental synchronization policy and transactional ports.

This module coordinates synthetic/testable contracts only. Concrete source
readers must use existing trusted, read-only connector authorization; concrete
storage adapters must atomically publish rows and checkpoints.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Callable
from datetime import datetime, timezone
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AuthorizationDenied as AnalyticsAuthorizationDenied,
    AnalyticsAuthorizationPort,
    AnalyticsDataset,
    AnalyticsOperationControl,
    StoredAnalyticsRow,
    assert_authorized,
    assert_operation_active,
)
from dashboard_api.analytics.sync_cancellation import (
    CANCELLATION_GRACE_SECONDS,
    FencedCancellation,
    ProviderDeadlineExceeded,
    pending_commit,
    retain_commit_fence,
    run_provider_bounded,
)
from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied as SourceAuthorizationDenied,
    TenantScope,
)

from .sync_limits import validate_sync_control

_SYNC_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"


class SyncOperation(StrEnum):
    UPSERT = "upsert"
    DELETE = "delete"


class SyncFreshness(StrEnum):
    CURRENT = "current"
    IN_PROGRESS = "in_progress"
    STALE = "stale"
    UNAVAILABLE = "unavailable"


class SyncIssue(StrEnum):
    AUTHORIZATION_UNAVAILABLE = "authorization_unavailable"
    SOURCE_UNAVAILABLE = "source_unavailable"
    DESTINATION_UNAVAILABLE = "destination_unavailable"
    SOURCE_GAP = "source_gap"
    SOURCE_STALE = "source_stale"
    SOURCE_REVISION_CHANGED = "source_revision_changed"
    CHECKPOINT_INVALID = "checkpoint_invalid"
    REQUEST_LIMIT = "request_limit_exceeded"
    INVALID_RECEIPT = "invalid_commit_receipt"
    DEADLINE = "deadline_exceeded"


class SyncContractError(Exception):
    """Stable, safe sync contract failure without provider diagnostics."""

    def __init__(self, issue: SyncIssue) -> None:
        self.issue = issue
        super().__init__(issue.value)

    def __str__(self) -> str:
        return self.issue.value


class SyncSourceUnavailable(Exception):
    """Synthetic/read-port signal for a source that cannot provide changes."""


class SyncDestinationUnavailable(Exception):
    """Synthetic/storage-port signal for an unavailable analytical destination."""


class _SyncModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


def _require_utc(value: datetime | None) -> datetime | None:
    if value is not None and (
        value.tzinfo is None or value.utcoffset() != timezone.utc.utcoffset(value)
    ):
        raise ValueError("sync timestamps must be timezone-aware UTC")
    return value


class SyncChange(_SyncModel):
    """One ordered change-log item; deletion is a tombstone, never a source write."""

    sequence: int = Field(ge=1)
    event_id: str = Field(min_length=1, max_length=128, pattern=_SYNC_ID)
    operation: SyncOperation
    row_id: str = Field(min_length=1, max_length=128, pattern=_SYNC_ID)
    row: StoredAnalyticsRow | None = None

    @model_validator(mode="after")
    def row_matches_operation(self) -> SyncChange:
        if self.operation is SyncOperation.UPSERT:
            if self.row is None or self.row.row_id != self.row_id:
                raise ValueError("upsert requires a row matching its row ID")
        elif self.row is not None:
            raise ValueError("delete changes carry only a tombstone row ID")
        return self


class SourceChangePage(_SyncModel):
    """A bounded contiguous slice from one immutable source revision."""

    dataset: AnalyticsDataset
    after_sequence: int = Field(ge=0)
    next_sequence: int = Field(ge=0)
    source_watermark: int = Field(ge=0)
    source_as_of: datetime
    changes: tuple[SyncChange, ...] = Field(max_length=1_000)
    has_more: bool

    @field_validator("source_as_of")
    @classmethod
    def source_time_is_utc(cls, value: datetime) -> datetime:
        _require_utc(value)
        return value

    @field_validator("changes")
    @classmethod
    def suppress_identical_duplicate_deliveries(
        cls, changes: tuple[SyncChange, ...]
    ) -> tuple[SyncChange, ...]:
        by_id: dict[str, SyncChange] = {}
        unique: list[SyncChange] = []
        for change in changes:
            prior = by_id.get(change.event_id)
            if prior is None:
                by_id[change.event_id] = change
                unique.append(change)
            elif prior != change:
                raise ValueError("duplicate event ID has conflicting content")
        return tuple(unique)

    @model_validator(mode="after")
    def change_sequence_is_contiguous(self) -> SourceChangePage:
        expected = self.after_sequence
        for change in self.changes:
            expected += 1
            if change.sequence != expected:
                raise ValueError("source change sequence contains a gap or regression")
        if self.next_sequence != expected:
            raise ValueError("next sequence does not match the delivered changes")
        if self.source_watermark < self.next_sequence:
            raise ValueError("source watermark precedes delivered data")
        if self.has_more != (self.next_sequence < self.source_watermark):
            raise ValueError("continuation flag does not match the source watermark")
        if self.has_more and not self.changes:
            raise ValueError("an incomplete page must advance its checkpoint")
        return self


class SyncCheckpoint(_SyncModel):
    """Durable source cursor plus last fully synchronized freshness watermark."""

    dataset: AnalyticsDataset
    last_sequence: int = Field(ge=0)
    observed_source_as_of: datetime
    complete_through_sequence: int = Field(ge=0)
    fresh_source_as_of: datetime | None = None
    fresh_committed_at: datetime | None = None

    @field_validator("observed_source_as_of", "fresh_source_as_of", "fresh_committed_at")
    @classmethod
    def checkpoint_times_are_utc(cls, value: datetime | None) -> datetime | None:
        return _require_utc(value)

    @model_validator(mode="after")
    def freshness_does_not_outrun_progress(self) -> SyncCheckpoint:
        if self.complete_through_sequence > self.last_sequence:
            raise ValueError("complete watermark cannot exceed committed progress")
        if (self.fresh_source_as_of is None) != (self.fresh_committed_at is None):
            raise ValueError("freshness time and completion time must be paired")
        if self.complete_through_sequence > 0 and self.fresh_source_as_of is None:
            raise ValueError("completed progress requires freshness timestamps")
        if (
            self.fresh_source_as_of is not None
            and self.observed_source_as_of < self.fresh_source_as_of
        ):
            raise ValueError("observed source time cannot predate completed freshness")
        if (
            self.fresh_source_as_of is not None
            and self.fresh_committed_at is not None
            and self.fresh_committed_at < self.fresh_source_as_of
        ):
            raise ValueError("freshness cannot be committed before its source observation")
        return self


class SyncCommitRequest(_SyncModel):
    """One atomic analytical write plus checkpoint compare-and-set request."""

    dataset: AnalyticsDataset
    expected_sequence: int = Field(ge=0)
    next_sequence: int = Field(ge=0)
    source_watermark: int = Field(ge=0)
    source_as_of: datetime
    committed_at: datetime
    changes: tuple[SyncChange, ...] = Field(max_length=1_000)
    idempotency_key: str = Field(min_length=64, max_length=64, pattern=r"^[a-f0-9]{64}$")

    @field_validator("source_as_of")
    @classmethod
    def source_time_is_utc(cls, value: datetime) -> datetime:
        _require_utc(value)
        return value

    @field_validator("committed_at")
    @classmethod
    def committed_time_is_utc(cls, value: datetime) -> datetime:
        _require_utc(value)
        return value

    @model_validator(mode="after")
    def request_matches_changes(self) -> SyncCommitRequest:
        if self.source_as_of > self.committed_at:
            raise ValueError("source observation cannot be later than authoritative commit time")
        if self.next_sequence != self.expected_sequence + len(self.changes):
            raise ValueError("checkpoint movement must match change count")
        if self.next_sequence > self.source_watermark:
            raise ValueError("checkpoint cannot pass the source watermark")
        for offset, change in enumerate(self.changes, start=1):
            if change.sequence != self.expected_sequence + offset:
                raise ValueError("commit changes must be contiguous")
        return self


class SyncCommitReceipt(_SyncModel):
    """Verified full-batch acknowledgment from atomic analytical persistence."""

    checkpoint: SyncCheckpoint
    processed_changes: int = Field(ge=0)
    applied_changes: int = Field(ge=0)
    duplicate: bool

    @model_validator(mode="after")
    def receipt_counts_are_consistent(self) -> SyncCommitReceipt:
        if self.applied_changes > self.processed_changes:
            raise ValueError("applied changes cannot exceed processed changes")
        if self.duplicate and self.applied_changes:
            raise ValueError("an idempotent batch replay applies no changes")
        return self


class SyncOutcome(_SyncModel):
    dataset: AnalyticsDataset
    freshness: SyncFreshness
    checkpoint: SyncCheckpoint | None
    applied_changes: int = Field(ge=0)
    issue: SyncIssue | None = None
    duplicate: bool = False

    @model_validator(mode="after")
    def checkpoint_matches_dataset(self) -> SyncOutcome:
        if self.checkpoint is not None and self.checkpoint.dataset != self.dataset:
            raise ValueError("outcome checkpoint must match its dataset revision")
        if self.freshness is SyncFreshness.CURRENT and self.issue is not None:
            raise ValueError("current sync cannot carry an unresolved issue")
        if self.freshness in {SyncFreshness.STALE, SyncFreshness.UNAVAILABLE} and self.issue is None:
            raise ValueError("stale or unavailable sync requires an issue")
        return self


class IncrementalChangeReader(Protocol):
    """Read-only source port; implementations recheck scope and source revision.

    No source mutation operation is exposed. A concrete reader must use the
    approved read-only connector and current credential/membership authorization.
    """

    async def read_changes(
        self,
        *,
        scope: TenantScope,
        dataset: AnalyticsDataset,
        after_sequence: int,
        limit: int,
        control: AnalyticsOperationControl,
    ) -> SourceChangePage: ...


class SyncStorage(Protocol):
    """Transactional destination port for analytics writes and sync checkpoints."""

    async def load_checkpoint(
        self,
        *,
        scope: TenantScope,
        grant: AccessGrant,
        dataset: AnalyticsDataset,
        control: AnalyticsOperationControl,
    ) -> SyncCheckpoint | None: ...

    async def commit_batch(
        self,
        *,
        scope: TenantScope,
        grant: AccessGrant,
        request: SyncCommitRequest,
        control: AnalyticsOperationControl,
    ) -> SyncCommitReceipt:
        """Atomically write all changes and CAS the checkpoint.

        On a matching idempotency key, return the original checkpoint with a
        duplicate marker and zero newly applied changes. Check grant revocation
        and resource/revision binding in the same transaction as the change and
        checkpoint commit.
        """
        ...


class IncrementalSync:
    """Authorize, read and atomically publish one bounded incremental page."""

    def __init__(
        self,
        *,
        authorization: AnalyticsAuthorizationPort,
        source: IncrementalChangeReader,
        storage: SyncStorage,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._authorization = authorization
        self._source = source
        self._storage = storage
        self._clock = clock

    @staticmethod
    def _fence_key(
        scope: TenantScope, dataset: AnalyticsDataset
    ) -> tuple[UUID, str, str, int, int]:
        return (
            scope.tenant_id,
            dataset.dataset_id,
            dataset.source_id,
            dataset.source_revision,
            dataset.dataset_revision,
        )

    async def run(
        self,
        *,
        scope: TenantScope,
        dataset: AnalyticsDataset,
        control: AnalyticsOperationControl,
    ) -> SyncOutcome:
        """Commit at most one page; gaps and failures never advance freshness."""

        control = validate_sync_control(control)
        assert_operation_active(control)
        if (
            not isinstance(scope, TenantScope)
            or type(scope.tenant_id) is not UUID
            or not isinstance(scope.subject, str)
            or not scope.subject.strip()
        ):
            raise AnalyticsAuthorizationDenied("analytics access denied")
        if type(dataset) is not AnalyticsDataset:
            raise AnalyticsAuthorizationDenied("analytics access denied")
        try:
            dataset = AnalyticsDataset.model_validate(dataset.model_dump(), strict=True)
        except (TypeError, ValueError):
            raise AnalyticsAuthorizationDenied("analytics access denied") from None
        fence_key = self._fence_key(scope, dataset)
        if pending_commit(self._storage, fence_key) is not None:
            return _failed_outcome(dataset, None, SyncIssue.DESTINATION_UNAVAILABLE)
        checkpoint: SyncCheckpoint | None = None
        loop = asyncio.get_running_loop()
        deadline_at = loop.time() + control.limits.deadline_seconds
        bounded_control = AnalyticsOperationControl(
            limits=control.limits,
            cancellation=FencedCancellation(control.cancellation),
        )
        try:
            async with asyncio.timeout(control.limits.deadline_seconds):
                assert_operation_active(bounded_control)
                try:
                    grant = await run_provider_bounded(
                        self._authorization.authorize(
                            scope=scope,
                            dataset=dataset,
                            action=AccessAction.WRITE_ANALYTICAL,
                            control=bounded_control,
                        ),
                        cancellation=bounded_control.cancellation,
                        deadline_at=deadline_at,
                        cancellation_grace_seconds=CANCELLATION_GRACE_SECONDS,
                    )
                except ProviderDeadlineExceeded:
                    return _failed_outcome(dataset, None, SyncIssue.DEADLINE)
                except asyncio.CancelledError:
                    raise
                except AnalyticsAuthorizationDenied:
                    raise
                except Exception:
                    return _failed_outcome(dataset, None, SyncIssue.AUTHORIZATION_UNAVAILABLE)
                assert_operation_active(bounded_control)
                grant = _validate_grant(grant)
                assert_authorized(
                    grant=grant,
                    scope=scope,
                    dataset=dataset,
                    action=AccessAction.WRITE_ANALYTICAL,
                )
                try:
                    checkpoint = await run_provider_bounded(
                        self._storage.load_checkpoint(
                            scope=scope, grant=grant, dataset=dataset, control=bounded_control
                        ),
                        cancellation=bounded_control.cancellation,
                        deadline_at=deadline_at,
                        cancellation_grace_seconds=CANCELLATION_GRACE_SECONDS,
                    )
                except ProviderDeadlineExceeded:
                    return _failed_outcome(dataset, None, SyncIssue.DEADLINE)
                except asyncio.CancelledError:
                    raise
                except (AnalyticsAuthorizationDenied, SourceAuthorizationDenied):
                    raise
                except Exception:
                    return _failed_outcome(dataset, None, SyncIssue.DESTINATION_UNAVAILABLE)
                assert_operation_active(bounded_control)
                try:
                    checkpoint_checked_at = _now_utc(self._clock)
                except SyncContractError as error:
                    return _failed_outcome(dataset, None, error.issue)
                try:
                    checkpoint = _validate_checkpoint(
                        checkpoint,
                        not_after=checkpoint_checked_at,
                    )
                except SyncContractError as error:
                    return _failed_outcome(dataset, None, error.issue)
                if checkpoint is not None and checkpoint.dataset != dataset:
                    return _failed_outcome(dataset, None, SyncIssue.SOURCE_REVISION_CHANGED)
                after_sequence = checkpoint.last_sequence if checkpoint is not None else 0
                try:
                    raw_page = await run_provider_bounded(
                        self._source.read_changes(
                            scope=scope,
                            dataset=dataset,
                            after_sequence=after_sequence,
                            limit=control.limits.max_page_size,
                            control=bounded_control,
                        ),
                        cancellation=bounded_control.cancellation,
                        deadline_at=deadline_at,
                        cancellation_grace_seconds=CANCELLATION_GRACE_SECONDS,
                    )
                except ProviderDeadlineExceeded:
                    return _failed_outcome(dataset, checkpoint, SyncIssue.DEADLINE)
                except asyncio.CancelledError:
                    raise
                except (AnalyticsAuthorizationDenied, SourceAuthorizationDenied):
                    raise
                except SyncSourceUnavailable:
                    return _failed_outcome(dataset, checkpoint, SyncIssue.SOURCE_UNAVAILABLE)
                except Exception:
                    return _failed_outcome(dataset, checkpoint, SyncIssue.SOURCE_UNAVAILABLE)
                assert_operation_active(control)
                try:
                    page = _validate_page(raw_page)
                except SyncContractError as error:
                    return _failed_outcome(dataset, checkpoint, error.issue)
                try:
                    committed_at = _now_utc(self._clock)
                except SyncContractError as error:
                    return _failed_outcome(dataset, checkpoint, error.issue)
                issue = _page_issue(
                    dataset=dataset,
                    checkpoint=checkpoint,
                    page=page,
                    control=control,
                    committed_at=committed_at,
                )
                if issue is not None:
                    return _failed_outcome(dataset, checkpoint, issue)
                key = _idempotency_key(scope=scope, dataset=dataset, page=page)
                try:
                    request = SyncCommitRequest(
                        dataset=dataset,
                        expected_sequence=after_sequence,
                        next_sequence=page.next_sequence,
                        source_watermark=page.source_watermark,
                        source_as_of=page.source_as_of,
                        committed_at=committed_at,
                        changes=page.changes,
                        idempotency_key=key,
                    )
                except SyncContractError as error:
                    return _failed_outcome(dataset, checkpoint, error.issue)
                try:
                    if pending_commit(self._storage, fence_key) is not None:
                        return _failed_outcome(
                            dataset, checkpoint, SyncIssue.DESTINATION_UNAVAILABLE
                        )

                    def retain_commit(task: asyncio.Task) -> None:
                        retain_commit_fence(self._storage, fence_key, task)

                    receipt = await run_provider_bounded(
                        self._storage.commit_batch(
                            scope=scope,
                            grant=grant,
                            request=request,
                            control=bounded_control,
                        ),
                        cancellation=bounded_control.cancellation,
                        deadline_at=deadline_at,
                        cancellation_grace_seconds=CANCELLATION_GRACE_SECONDS,
                        on_pending=retain_commit,
                    )
                except ProviderDeadlineExceeded:
                    return _failed_outcome(dataset, checkpoint, SyncIssue.DEADLINE)
                except asyncio.CancelledError:
                    raise
                except (AnalyticsAuthorizationDenied, SourceAuthorizationDenied):
                    raise
                except Exception:
                    return _failed_outcome(dataset, checkpoint, SyncIssue.DESTINATION_UNAVAILABLE)
                assert_operation_active(bounded_control)
                if not _valid_receipt(receipt, request, checkpoint):
                    return _failed_outcome(dataset, checkpoint, SyncIssue.INVALID_RECEIPT)
                if loop.time() >= deadline_at:
                    return _failed_outcome(dataset, checkpoint, SyncIssue.DEADLINE)
                freshness = (
                    SyncFreshness.IN_PROGRESS
                    if page.has_more
                    else SyncFreshness.CURRENT
                )
                return SyncOutcome(
                    dataset=dataset,
                    freshness=freshness,
                    checkpoint=receipt.checkpoint,
                    applied_changes=receipt.applied_changes,
                    duplicate=receipt.duplicate,
                )
        except asyncio.CancelledError:
            raise
        except TimeoutError:
            return _failed_outcome(dataset, checkpoint, SyncIssue.DEADLINE)


def _validate_page(raw_page: SourceChangePage) -> SourceChangePage:
    if type(raw_page) is not SourceChangePage:
        raise SyncContractError(SyncIssue.SOURCE_GAP)
    try:
        return SourceChangePage.model_validate(raw_page.model_dump(), strict=True)
    except (TypeError, ValueError):
        raise SyncContractError(SyncIssue.SOURCE_GAP) from None


def _validate_checkpoint(
    raw_checkpoint: SyncCheckpoint | None,
    *,
    not_after: datetime | None = None,
) -> SyncCheckpoint | None:
    try:
        if raw_checkpoint is None:
            return None
        if type(raw_checkpoint) is not SyncCheckpoint:
            raise ValueError("checkpoint must be an exact SyncCheckpoint")
        checkpoint = SyncCheckpoint.model_validate(raw_checkpoint.model_dump(), strict=True)
        if not_after is not None:
            _require_utc(not_after)
            if checkpoint.observed_source_as_of > not_after:
                raise ValueError("observed source time is in the future")
            if (
                checkpoint.fresh_source_as_of is not None
                and checkpoint.fresh_source_as_of > not_after
            ):
                raise ValueError("freshness source time is in the future")
            if (
                checkpoint.fresh_committed_at is not None
                and checkpoint.fresh_committed_at > not_after
            ):
                raise ValueError("freshness commit time is in the future")
        return checkpoint
    except Exception:
        raise SyncContractError(SyncIssue.CHECKPOINT_INVALID) from None


def _validate_grant(raw_grant: AccessGrant) -> AccessGrant:
    if type(raw_grant) is not AccessGrant or type(raw_grant.dataset) is not AnalyticsDataset:
        raise AnalyticsAuthorizationDenied("analytics access denied")
    try:
        dataset = AnalyticsDataset.model_validate(raw_grant.dataset.model_dump(), strict=True)
        return AccessGrant(
            scope=raw_grant.scope,
            dataset=dataset,
            actions=raw_grant.actions,
            grant_id=raw_grant.grant_id,
            authorization_revision=raw_grant.authorization_revision,
        )
    except (TypeError, ValueError):
        raise AnalyticsAuthorizationDenied("analytics access denied") from None


def _now_utc(clock: Callable[[], datetime]) -> datetime:
    try:
        value = clock()
        if not isinstance(value, datetime):
            raise ValueError
        _require_utc(value)
        return value
    except (TypeError, ValueError):
        raise SyncContractError(SyncIssue.SOURCE_STALE) from None


def _page_issue(
    *,
    dataset: AnalyticsDataset,
    checkpoint: SyncCheckpoint | None,
    page: SourceChangePage,
    control: AnalyticsOperationControl,
    committed_at: datetime,
) -> SyncIssue | None:
    if page.dataset != dataset:
        return SyncIssue.SOURCE_REVISION_CHANGED
    expected = checkpoint.last_sequence if checkpoint is not None else 0
    if page.after_sequence != expected or page.next_sequence < expected:
        return SyncIssue.SOURCE_GAP
    if len(page.changes) > control.limits.max_page_size or len(page.changes) > control.limits.max_rows:
        return SyncIssue.REQUEST_LIMIT
    if any(change.row is not None and len(change.row.fields) > control.limits.max_fields for change in page.changes):
        return SyncIssue.REQUEST_LIMIT
    if len(page.model_dump_json().encode("utf-8")) > control.limits.max_bytes:
        return SyncIssue.REQUEST_LIMIT
    if page.source_as_of > committed_at:
        return SyncIssue.SOURCE_STALE
    if checkpoint is not None:
        if page.source_watermark < checkpoint.last_sequence:
            return SyncIssue.SOURCE_GAP
        if page.source_as_of < checkpoint.observed_source_as_of:
            return SyncIssue.SOURCE_STALE
    return None


def _idempotency_key(
    *, scope: TenantScope, dataset: AnalyticsDataset, page: SourceChangePage
) -> str:
    canonical = json.dumps(
        {
            "tenant_id": str(scope.tenant_id),
            "dataset": dataset.model_dump(mode="json"),
            "after_sequence": page.after_sequence,
            "next_sequence": page.next_sequence,
            "source_watermark": page.source_watermark,
            "source_as_of": page.source_as_of.isoformat(),
            "changes": [change.model_dump(mode="json") for change in page.changes],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _valid_receipt(
    receipt: SyncCommitReceipt,
    request: SyncCommitRequest,
    previous: SyncCheckpoint | None,
) -> bool:
    try:
        if type(receipt) is not SyncCommitReceipt or type(request) is not SyncCommitRequest:
            return False
        request = SyncCommitRequest.model_validate(request.model_dump(), strict=True)
        previous = _validate_checkpoint(previous, not_after=request.committed_at)
        receipt_data = receipt.model_dump()
        validated = SyncCommitReceipt.model_validate(receipt_data, strict=True)
        checkpoint = _validate_checkpoint(
            validated.checkpoint,
            not_after=request.committed_at,
        )
        if checkpoint is None:
            return False
    except Exception:
        return False
    common = (
        checkpoint.dataset == request.dataset
        and checkpoint.last_sequence == request.next_sequence
        and validated.processed_changes == len(request.changes)
        and validated.applied_changes <= validated.processed_changes
        and checkpoint.observed_source_as_of == request.source_as_of
    )
    if not common:
        return False
    if request.next_sequence == request.source_watermark:
        freshness_time_valid = (
            checkpoint.fresh_committed_at is not None
            if validated.duplicate
            else checkpoint.fresh_committed_at == request.committed_at
        )
        return (
            checkpoint.complete_through_sequence == request.source_watermark
            and checkpoint.fresh_source_as_of == request.source_as_of
            and freshness_time_valid
            and (
                previous is None
                or previous.fresh_committed_at is None
                or checkpoint.fresh_committed_at >= previous.fresh_committed_at
            )
        )
    previous_complete = previous.complete_through_sequence if previous is not None else 0
    previous_fresh_as_of = previous.fresh_source_as_of if previous is not None else None
    previous_fresh_committed_at = previous.fresh_committed_at if previous is not None else None
    return (
        checkpoint.complete_through_sequence == previous_complete
        and checkpoint.complete_through_sequence <= request.expected_sequence
        and checkpoint.fresh_source_as_of == previous_fresh_as_of
        and checkpoint.fresh_committed_at == previous_fresh_committed_at
    )


def _failed_outcome(
    dataset: AnalyticsDataset,
    checkpoint: SyncCheckpoint | None,
    issue: SyncIssue,
) -> SyncOutcome:
    freshness = (
        SyncFreshness.STALE
        if checkpoint is not None and checkpoint.fresh_source_as_of is not None
        else SyncFreshness.UNAVAILABLE
    )
    return SyncOutcome(
        dataset=dataset,
        freshness=freshness,
        checkpoint=checkpoint,
        applied_changes=0,
        issue=issue,
    )
