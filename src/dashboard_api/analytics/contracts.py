"""Typed, tenant-scoped and engine-neutral analytical boundaries.

These are interfaces and contract validators, not an authorization provider,
storage engine or query implementation. A server-side authorization component
must mint each grant from current membership/resource/revision state and
re-check revocation when work executes. Implementations must operate only on
the analytical store; source connectors remain read-only.
"""

from __future__ import annotations

import asyncio
import math
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Protocol, TypeAlias

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

from dashboard_api.security.tenant_authorization import TenantScope

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
_CURSOR_MAX_LENGTH = 4096

AnalyticsScalar: TypeAlias = (
    StrictBool | StrictInt | StrictFloat | StrictStr | Decimal | date | datetime
)


class AccessAction(StrEnum):
    """Separate grants for data reads, structured queries and internal writes."""

    READ = "read"
    QUERY = "query"
    WRITE_ANALYTICAL = "write_analytical"


class AnalyticsValueState(StrEnum):
    """A value state is explicit; absence, SQL NULL, zero and freshness differ."""

    VALUE = "value"
    MISSING = "missing"
    NULL = "null"
    STALE = "stale"
    UNAVAILABLE = "unavailable"
    UNSUPPORTED = "unsupported"


class AnalyticsQueryStatus(StrEnum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


class QueryIssue(StrEnum):
    SOURCE_STALE = "source_stale"
    SOURCE_UNAVAILABLE = "source_unavailable"
    UNSUPPORTED_CAPABILITY = "unsupported_capability"
    INCOMPLETE_SOURCE = "incomplete_source"


class FilterOperator(StrEnum):
    EQ = "eq"
    NE = "ne"
    LT = "lt"
    LTE = "lte"
    GT = "gt"
    GTE = "gte"
    IN = "in"
    NOT_IN = "not_in"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"


class OrderDirection(StrEnum):
    ASC = "asc"
    DESC = "desc"


class AggregateOperation(StrEnum):
    COUNT = "count"
    SUM = "sum"
    AVERAGE = "average"
    MINIMUM = "minimum"
    MAXIMUM = "maximum"


class ContractViolationCode(StrEnum):
    INVALID_GRANT = "ANALYTICS_ACCESS_DENIED"
    REQUEST_LIMIT = "ANALYTICS_REQUEST_LIMIT_EXCEEDED"
    RESULT_LIMIT = "ANALYTICS_RESULT_LIMIT_EXCEEDED"
    RESOURCE_MISMATCH = "ANALYTICS_RESOURCE_MISMATCH"
    RESULT_SHAPE = "ANALYTICS_RESULT_INVALID"
    RESULT_BYTES_MISMATCH = "ANALYTICS_RESULT_BYTES_MISMATCH"


class AuthorizationDenied(Exception):
    """Safe, non-diagnostic denial for a missing or mismatched access grant."""

    def __str__(self) -> str:
        return ContractViolationCode.INVALID_GRANT.value


class ContractViolation(Exception):
    """Stable contract failure without storage/provider diagnostics."""

    def __init__(self, code: ContractViolationCode) -> None:
        self.code = code
        super().__init__(code.value)


class _FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class AnalyticsDataset(_FrozenModel):
    """Exact analytical dataset and source revision bound by authorization."""

    dataset_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    source_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    source_revision: int = Field(ge=1)
    dataset_revision: int = Field(ge=0)


class AccessGrant(_FrozenModel):
    """Server-minted authority for one tenant, dataset and explicit action set.

    This value is not self-authenticating. Callers must obtain it from the
    server-side authorization port; storage/query implementations must verify
    current grant/revocation state at execution time.
    """

    scope: TenantScope
    dataset: AnalyticsDataset
    actions: frozenset[AccessAction] = Field(min_length=1)
    grant_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    authorization_revision: int = Field(ge=1)


class AnalyticsCell(_FrozenModel):
    """Tagged scalar state preserving zero, missing, null and freshness/errors."""

    state: AnalyticsValueState
    value: AnalyticsScalar | None = None
    issue: QueryIssue | None = None
    observed_at: datetime | None = None

    @field_validator("observed_at")
    @classmethod
    def observed_at_is_utc_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and (
            value.tzinfo is None
            or value.utcoffset() != timezone.utc.utcoffset(value)
        ):
            raise ValueError("observation timestamp must be timezone-aware UTC")
        return value

    @field_validator("value")
    @classmethod
    def finite_value(cls, value: AnalyticsScalar | None) -> AnalyticsScalar | None:
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite floating point values are unsupported")
        if isinstance(value, Decimal) and not value.is_finite():
            raise ValueError("non-finite decimal values are unsupported")
        return value

    @model_validator(mode="after")
    def validate_state_value(self) -> AnalyticsCell:
        if self.state is AnalyticsValueState.VALUE and self.value is None:
            raise ValueError("value state requires a non-null scalar")
        if self.state in {
            AnalyticsValueState.MISSING,
            AnalyticsValueState.NULL,
            AnalyticsValueState.UNAVAILABLE,
            AnalyticsValueState.UNSUPPORTED,
        } and self.value is not None:
            raise ValueError("non-value state cannot carry a scalar")
        if (
            self.state in {AnalyticsValueState.MISSING, AnalyticsValueState.NULL}
            and self.issue is not None
        ):
            raise ValueError("missing and null states cannot carry an availability issue")
        if self.state is AnalyticsValueState.UNAVAILABLE and self.issue not in {
            QueryIssue.SOURCE_UNAVAILABLE,
            QueryIssue.INCOMPLETE_SOURCE,
        }:
            raise ValueError("unavailable state requires an unavailable or incomplete-source issue")
        if (
            self.state is AnalyticsValueState.UNSUPPORTED
            and self.issue is not QueryIssue.UNSUPPORTED_CAPABILITY
        ):
            raise ValueError("unsupported state requires the unsupported-capability issue")
        if self.state is AnalyticsValueState.STALE and self.issue not in {None, QueryIssue.SOURCE_STALE}:
            raise ValueError("stale state cannot carry an unrelated issue")
        if self.state is AnalyticsValueState.STALE and self.observed_at is None:
            raise ValueError("stale value requires its observation timestamp")
        if self.state is not AnalyticsValueState.STALE and self.observed_at is not None:
            raise ValueError("observation timestamp is reserved for stale values")
        if self.state is AnalyticsValueState.VALUE and self.issue is not None:
            raise ValueError("current value cannot carry a failure issue")
        return self

    @classmethod
    def present(cls, value: AnalyticsScalar) -> AnalyticsCell:
        """Build a present value; numeric zero and boolean false remain values."""
        return cls(state=AnalyticsValueState.VALUE, value=value)


class AnalyticsFieldValue(_FrozenModel):
    field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    cell: AnalyticsCell


class StoredAnalyticsRow(_FrozenModel):
    row_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    fields: tuple[AnalyticsFieldValue, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_fields(self) -> StoredAnalyticsRow:
        field_ids = [item.field_id for item in self.fields]
        if len(field_ids) != len(set(field_ids)):
            raise ValueError("row field IDs must be unique")
        return self


class FieldComparison(_FrozenModel):
    field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    operator: FilterOperator
    operand: AnalyticsScalar | tuple[AnalyticsScalar, ...] | None = None

    @model_validator(mode="after")
    def validate_operand(self) -> FieldComparison:
        if self.operator in {FilterOperator.IS_NULL, FilterOperator.IS_NOT_NULL}:
            if self.operand is not None:
                raise ValueError("null checks take no operand")
        elif self.operator in {FilterOperator.IN, FilterOperator.NOT_IN}:
            if not isinstance(self.operand, tuple) or not self.operand:
                raise ValueError("membership checks require a non-empty tuple")
        elif self.operand is None or isinstance(self.operand, tuple):
            raise ValueError("scalar comparison requires one scalar operand")
        return self


class SortField(_FrozenModel):
    field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    direction: OrderDirection


class AggregateField(_FrozenModel):
    output_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    operation: AggregateOperation
    field_id: str | None = Field(default=None, min_length=1, max_length=128, pattern=_OPAQUE_ID)

    @model_validator(mode="after")
    def validate_source_field(self) -> AggregateField:
        if self.operation is AggregateOperation.COUNT:
            return self
        if self.field_id is None:
            raise ValueError("non-count aggregation requires a source field")
        return self


class AnalyticsStorageRead(_FrozenModel):
    dataset: AnalyticsDataset
    field_ids: tuple[str, ...] = Field(min_length=1)
    page_size: int = Field(ge=1)
    cursor: str | None = Field(default=None, max_length=_CURSOR_MAX_LENGTH)

    @model_validator(mode="after")
    def unique_field_ids(self) -> AnalyticsStorageRead:
        if len(self.field_ids) != len(set(self.field_ids)):
            raise ValueError("requested field IDs must be unique")
        if any(not re.fullmatch(_OPAQUE_ID, value) for value in self.field_ids):
            raise ValueError("field IDs must be opaque identifiers")
        return self


class AnalyticsStorageWrite(_FrozenModel):
    """Bounded write batch for the internal analytical destination only."""

    dataset: AnalyticsDataset
    rows: tuple[StoredAnalyticsRow, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def consistent_batch_shape(self) -> AnalyticsStorageWrite:
        row_ids = [row.row_id for row in self.rows]
        if len(row_ids) != len(set(row_ids)):
            raise ValueError("batch row IDs must be unique")
        expected_fields = {field.field_id for field in self.rows[0].fields}
        if any({field.field_id for field in row.fields} != expected_fields for row in self.rows[1:]):
            raise ValueError("every stored field must have an explicit cell in each row")
        return self


class AnalyticsQuery(_FrozenModel):
    """Allowlisted field-based query; arbitrary SQL/engine text is unrepresentable."""

    dataset: AnalyticsDataset
    field_ids: tuple[str, ...] = ()
    group_by: tuple[str, ...] = ()
    aggregates: tuple[AggregateField, ...] = ()
    filters: tuple[FieldComparison, ...] = ()
    order_by: tuple[SortField, ...] = ()
    page_size: int = Field(ge=1)
    cursor: str | None = Field(default=None, max_length=_CURSOR_MAX_LENGTH)

    @model_validator(mode="after")
    def unique_query_fields(self) -> AnalyticsQuery:
        if len(self.field_ids) != len(set(self.field_ids)):
            raise ValueError("requested field IDs must be unique")
        if any(not re.fullmatch(_OPAQUE_ID, value) for value in self.field_ids):
            raise ValueError("field IDs must be opaque identifiers")
        sort_ids = [item.field_id for item in self.order_by]
        if len(sort_ids) != len(set(sort_ids)):
            raise ValueError("sort fields must be unique")
        if not self.field_ids and not self.aggregates:
            raise ValueError("query requires at least one projection or aggregate")
        if self.aggregates and set(self.group_by) != set(self.field_ids):
            raise ValueError("aggregate queries must group by all projected dimensions")
        if not self.aggregates and self.group_by:
            raise ValueError("grouping requires at least one aggregate")
        output_ids = [*self.field_ids, *(item.output_id for item in self.aggregates)]
        if len(output_ids) != len(set(output_ids)):
            raise ValueError("query output identifiers must be unique")
        if any(not re.fullmatch(_OPAQUE_ID, value) for value in self.group_by):
            raise ValueError("group fields must be opaque identifiers")
        if len(self.group_by) != len(set(self.group_by)):
            raise ValueError("group fields must be unique")
        if any(value not in output_ids for value in sort_ids):
            raise ValueError("sort fields must name a projected or aggregate output")
        return self


class AnalyticsQueryPage(_FrozenModel):
    dataset: AnalyticsDataset
    columns: tuple[str, ...] = Field(min_length=1)
    rows: tuple[StoredAnalyticsRow, ...] = ()
    status: AnalyticsQueryStatus
    issues: tuple[QueryIssue, ...] = ()
    next_cursor: str | None = Field(default=None, max_length=_CURSOR_MAX_LENGTH)
    encoded_bytes: int = Field(ge=0)
    as_of: datetime | None = None

    @field_validator("as_of")
    @classmethod
    def as_of_is_utc_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and (
            value.tzinfo is None
            or value.utcoffset() != timezone.utc.utcoffset(value)
        ):
            raise ValueError("result timestamp must be timezone-aware UTC")
        return value

    def canonical_payload_bytes(self) -> int:
        """UTF-8 bytes for the canonical result, excluding this count field."""

        return len(self.model_dump_json(exclude={"encoded_bytes"}).encode("utf-8"))

    @model_validator(mode="after")
    def validate_completeness(self) -> AnalyticsQueryPage:
        if len(self.columns) != len(set(self.columns)):
            raise ValueError("result columns must be unique")
        if self.status is AnalyticsQueryStatus.COMPLETE and self.issues:
            raise ValueError("complete result cannot hide result issues")
        if self.status is AnalyticsQueryStatus.PARTIAL and not self.issues:
            raise ValueError("partial result requires an explicit issue code")
        if (
            self.status in {AnalyticsQueryStatus.COMPLETE, AnalyticsQueryStatus.PARTIAL}
            and self.as_of is None
        ):
            raise ValueError("available result requires its snapshot timestamp")
        if self.status is AnalyticsQueryStatus.UNAVAILABLE:
            if self.rows or self.next_cursor is not None or not self.issues:
                raise ValueError("unavailable result requires an issue and no rows or cursor")
        return self


class StorageWriteReceipt(_FrozenModel):
    dataset: AnalyticsDataset
    stored_rows: int = Field(ge=0)


class AnalyticsOperationLimits(_FrozenModel):
    """Server-supplied limits that may lower, but never exceed, hard ceilings."""

    deadline_seconds: float = Field(gt=0, le=10.0)
    max_rows: int = Field(ge=1, le=10_000)
    max_bytes: int = Field(ge=1, le=10 * 1024 * 1024)
    max_page_size: int = Field(ge=1, le=1_000)
    max_fields: int = Field(ge=1)
    max_filters: int = Field(ge=0)

    @field_validator("deadline_seconds")
    @classmethod
    def deadline_is_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("deadline must be finite")
        return value

    @model_validator(mode="after")
    def page_within_result_limit(self) -> AnalyticsOperationLimits:
        if self.max_page_size > self.max_rows:
            raise ValueError("maximum page size cannot exceed maximum rows")
        return self


class CancellationSignal(Protocol):
    """Cancellation object shared by the caller and one storage/query operation."""

    def is_set(self) -> bool: ...


@dataclass(frozen=True, slots=True)
class AnalyticsOperationControl:
    limits: AnalyticsOperationLimits
    cancellation: CancellationSignal


class AnalyticsAuthorizationPort(Protocol):
    """Current server-side authorization; caller must not construct grants."""

    async def authorize(
        self,
        *,
        scope: TenantScope,
        dataset: AnalyticsDataset,
        action: AccessAction,
        control: AnalyticsOperationControl,
    ) -> AccessGrant:
        """Fail closed on absent membership, resource ownership or revision."""
        ...


class AnalyticsStorage(Protocol):
    """Internal analytical store; source connections/writes are outside this port.

    A write batch is atomic all-or-none. Durable sync checkpoint advancement
    and idempotent retry behavior are defined by the dependent sync contract.
    """

    async def read_page(
        self,
        *,
        scope: TenantScope,
        grant: AccessGrant,
        request: AnalyticsStorageRead,
        control: AnalyticsOperationControl,
    ) -> AnalyticsQueryPage:
        """Read one bounded page from the authorized analytical destination."""
        ...

    async def write_batch(
        self,
        *,
        scope: TenantScope,
        grant: AccessGrant,
        request: AnalyticsStorageWrite,
        control: AnalyticsOperationControl,
    ) -> StorageWriteReceipt:
        """Atomically write only to the analytics destination and return a full receipt."""
        ...


class AnalyticsQueryExecutor(Protocol):
    """Structured-query port with no engine/dialect-specific request surface."""

    async def execute(
        self,
        *,
        scope: TenantScope,
        grant: AccessGrant,
        request: AnalyticsQuery,
        control: AnalyticsOperationControl,
    ) -> AnalyticsQueryPage:
        """Execute one bounded, authorized query and return explicit completeness."""
        ...


def assert_operation_active(control: AnalyticsOperationControl) -> None:
    """Raise cancellation before returning or committing work for a cancelled call."""

    if control.cancellation.is_set():
        raise asyncio.CancelledError


def assert_authorized(
    *,
    grant: AccessGrant,
    scope: TenantScope,
    dataset: AnalyticsDataset,
    action: AccessAction,
) -> None:
    """Check grant binding only; current membership/revocation is the port's job."""

    if (
        grant.scope != scope
        or grant.dataset != dataset
        or action not in grant.actions
    ):
        raise AuthorizationDenied("analytics access denied")


def _within_request_limits(
    *,
    field_count: int,
    filter_count: int,
    page_size: int,
    limits: AnalyticsOperationLimits,
) -> None:
    if (
        field_count > limits.max_fields
        or filter_count > limits.max_filters
        or page_size > limits.max_page_size
    ):
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)


def _serialized_size(model: BaseModel) -> int:
    """Measure bounded canonical request representation without provider access."""

    return len(model.model_dump_json().encode("utf-8"))


def validate_storage_read(
    *,
    scope: TenantScope,
    grant: AccessGrant,
    request: AnalyticsStorageRead,
    control: AnalyticsOperationControl,
) -> None:
    assert_authorized(
        grant=grant,
        scope=scope,
        dataset=request.dataset,
        action=AccessAction.READ,
    )
    assert_operation_active(control)
    _within_request_limits(
        field_count=len(request.field_ids),
        filter_count=0,
        page_size=request.page_size,
        limits=control.limits,
    )
    if _serialized_size(request) > control.limits.max_bytes:
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)


def validate_storage_write(
    *,
    scope: TenantScope,
    grant: AccessGrant,
    request: AnalyticsStorageWrite,
    control: AnalyticsOperationControl,
) -> None:
    assert_authorized(
        grant=grant,
        scope=scope,
        dataset=request.dataset,
        action=AccessAction.WRITE_ANALYTICAL,
    )
    assert_operation_active(control)
        if (
            len(request.rows) > control.limits.max_rows
            or _serialized_size(request) > control.limits.max_bytes
        ):
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)
    if any(len(row.fields) > control.limits.max_fields for row in request.rows):
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)


def validate_query_request(
    *,
    scope: TenantScope,
    grant: AccessGrant,
    request: AnalyticsQuery,
    control: AnalyticsOperationControl,
) -> None:
    assert_authorized(
        grant=grant,
        scope=scope,
        dataset=request.dataset,
        action=AccessAction.QUERY,
    )
    assert_operation_active(control)
    _within_request_limits(
        field_count=len(request.field_ids) + len(request.aggregates),
        filter_count=len(request.filters),
        page_size=request.page_size,
        limits=control.limits,
    )
    if _serialized_size(request) > control.limits.max_bytes:
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)


def validate_query_page(
    *,
    scope: TenantScope,
    grant: AccessGrant,
    dataset: AnalyticsDataset,
    action: AccessAction,
    expected_columns: tuple[str, ...],
    page: AnalyticsQueryPage,
    control: AnalyticsOperationControl,
) -> None:
    """Reject scope drift, hidden truncation and over-budget result pages."""

    assert_operation_active(control)
    assert_authorized(
        grant=grant,
        scope=scope,
        dataset=dataset,
        action=action,
    )
    if grant.dataset != dataset or page.dataset != dataset:
        raise ContractViolation(ContractViolationCode.RESOURCE_MISMATCH)
    if page.columns != expected_columns:
        raise ContractViolation(ContractViolationCode.RESULT_SHAPE)
    if page.encoded_bytes != page.canonical_payload_bytes():
        raise ContractViolation(ContractViolationCode.RESULT_BYTES_MISMATCH)
    expected = set(expected_columns)
    for row in page.rows:
        actual = {field.field_id for field in row.fields}
        if actual != expected:
            raise ContractViolation(ContractViolationCode.RESULT_SHAPE)
        if any(
            field.cell.state is AnalyticsValueState.STALE
            and (
                page.as_of is None
                or field.cell.observed_at is None
                or field.cell.observed_at > page.as_of
            )
            for field in row.fields
        ):
            raise ContractViolation(ContractViolationCode.RESULT_SHAPE)
    if (
        len(page.rows) > control.limits.max_rows
        or len(page.rows) > control.limits.max_page_size
        or page.encoded_bytes > control.limits.max_bytes
    ):
        raise ContractViolation(ContractViolationCode.RESULT_LIMIT)


def validate_storage_write_receipt(
    *,
    scope: TenantScope,
    grant: AccessGrant,
    request: AnalyticsStorageWrite,
    receipt: StorageWriteReceipt,
) -> None:
    """Reject cross-resource or partial write receipts as successful completion."""

    assert_authorized(
        grant=grant,
        scope=scope,
        dataset=request.dataset,
        action=AccessAction.WRITE_ANALYTICAL,
    )
    if receipt.dataset != request.dataset:
        raise ContractViolation(ContractViolationCode.RESOURCE_MISMATCH)
    if receipt.stored_rows != len(request.rows):
        raise ContractViolation(ContractViolationCode.RESULT_SHAPE)


