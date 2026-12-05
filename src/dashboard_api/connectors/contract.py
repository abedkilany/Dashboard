"""Versioned async connector contract, with no driver or runtime dependencies.

An operation is read-only and must enforce its supplied limits. Implementations
must propagate ``asyncio.CancelledError`` after cancelling/closing any in-flight
source work, and must not return partial data as success after cancellation.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from dashboard_api.security.tenant_authorization import TenantScope

from .limits import ConnectorLimits

CONNECTOR_CONTRACT_VERSION = "1.0"


class ConnectorRequest(BaseModel):
    """Base for validated, engine-specific structured requests.

    Requests are data contracts. Implementations must not interpret arbitrary
    SQL text as a request.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")


class MetadataDiscoveryRequest(ConnectorRequest):
    """Normalized metadata discovery selection shared by database adapters."""

    schema_name: str = Field(default="public", min_length=1, max_length=128)
    object_name: str | None = Field(default=None, min_length=1, max_length=128)


class MetadataObjectType(StrEnum):
    TABLE = "table"
    VIEW = "view"
    MATERIALIZED_VIEW = "materialized_view"
    FOREIGN_TABLE = "foreign_table"
    UNSUPPORTED = "unsupported"


class MetadataLogicalType(StrEnum):
    BOOLEAN = "boolean"
    INTEGER = "integer"
    DECIMAL = "decimal"
    FLOAT = "float"
    STRING = "string"
    BINARY = "binary"
    DATE = "date"
    TIME = "time"
    TIMESTAMP = "timestamp"
    JSON = "json"
    UUID = "uuid"
    ARRAY = "array"
    OTHER = "other"


class MetadataColumn(BaseModel):
    """Normalized, value-free column metadata returned by discovery."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str = Field(min_length=1, max_length=128)
    object_name: str = Field(min_length=1, max_length=128)
    object_type: MetadataObjectType
    column_name: str = Field(min_length=1, max_length=128)
    ordinal_position: int = Field(ge=1)
    native_type: str = Field(min_length=1, max_length=256)
    logical_type: MetadataLogicalType
    nullable: bool
    row_query_supported: bool


class SourceIdentity(BaseModel):
    """Non-secret source metadata plus an opaque reference into a secret store."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$")
    engine: str = Field(min_length=1, max_length=64, pattern=r"^[a-z][a-z0-9_-]*$")
    secret_ref: str = Field(
        min_length=10,
        max_length=256,
        pattern=r"^secret://[A-Za-z0-9._/-]+$",
    )
    read_only: bool = True

    def __init__(self, **data: Any) -> None:
        # Apply the declared default when omitted, but reject every explicit
        # non-boolean or false value before Pydantic can coerce it.
        if "read_only" in data and data["read_only"] is not True:
            raise ValueError("source connector identity must be read-only")
        super().__init__(**data)


class ConnectorErrorCode(StrEnum):
    UNSUPPORTED_CAPABILITY = "CONNECTOR_UNSUPPORTED_CAPABILITY"
    INVALID_REQUEST = "CONNECTOR_INVALID_REQUEST"
    DEADLINE_EXCEEDED = "CONNECTOR_DEADLINE_EXCEEDED"
    RESULT_LIMIT_EXCEEDED = "CONNECTOR_RESULT_LIMIT_EXCEEDED"
    POOL_EXHAUSTED = "CONNECTOR_POOL_EXHAUSTED"
    SOURCE_UNAVAILABLE = "CONNECTOR_SOURCE_UNAVAILABLE"
    AUTHENTICATION_FAILED = "CONNECTOR_AUTHENTICATION_FAILED"
    PERMISSION_DENIED = "CONNECTOR_PERMISSION_DENIED"
    SCHEMA_CHANGED = "CONNECTOR_SCHEMA_CHANGED"
    INTERNAL = "CONNECTOR_INTERNAL"


class FailureKind(StrEnum):
    """Driver-neutral failure categories supplied by a future adapter boundary."""

    UNSUPPORTED_CAPABILITY = "unsupported_capability"
    INVALID_REQUEST = "invalid_request"
    DEADLINE = "deadline"
    RESULT_LIMIT = "result_limit"
    POOL_EXHAUSTED = "pool_exhausted"
    SOURCE_UNAVAILABLE = "source_unavailable"
    AUTHENTICATION = "authentication"
    PERMISSION = "permission"
    SCHEMA_CHANGED = "schema_changed"
    INTERNAL = "internal"


_FAILURE_CODES = {
    FailureKind.UNSUPPORTED_CAPABILITY: ConnectorErrorCode.UNSUPPORTED_CAPABILITY,
    FailureKind.INVALID_REQUEST: ConnectorErrorCode.INVALID_REQUEST,
    FailureKind.DEADLINE: ConnectorErrorCode.DEADLINE_EXCEEDED,
    FailureKind.RESULT_LIMIT: ConnectorErrorCode.RESULT_LIMIT_EXCEEDED,
    FailureKind.POOL_EXHAUSTED: ConnectorErrorCode.POOL_EXHAUSTED,
    FailureKind.SOURCE_UNAVAILABLE: ConnectorErrorCode.SOURCE_UNAVAILABLE,
    FailureKind.AUTHENTICATION: ConnectorErrorCode.AUTHENTICATION_FAILED,
    FailureKind.PERMISSION: ConnectorErrorCode.PERMISSION_DENIED,
    FailureKind.SCHEMA_CHANGED: ConnectorErrorCode.SCHEMA_CHANGED,
    FailureKind.INTERNAL: ConnectorErrorCode.INTERNAL,
}
_RETRYABLE_FAILURES = {
    FailureKind.DEADLINE,
    FailureKind.POOL_EXHAUSTED,
    FailureKind.SOURCE_UNAVAILABLE,
}


@dataclass(frozen=True)
class ConnectorError(Exception):
    """Safe, stable error classification; diagnostics never belong in public details."""

    code: ConnectorErrorCode
    retryable: bool = False
    details: Mapping[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return self.code.value


def map_failure(kind: FailureKind) -> ConnectorError:
    """Map normalized adapter failures to stable codes without leaking diagnostics."""

    return ConnectorError(
        code=_FAILURE_CODES[kind],
        retryable=kind in _RETRYABLE_FAILURES,
    )


@dataclass(frozen=True)
class OperationResult:
    """Read result accounting for both row and serialized-size ceilings."""

    rows: tuple[Mapping[str, Any], ...]
    row_count: int
    result_bytes: int
    next_page_token: str | None = None


class ConnectorOperation(Protocol):
    """Driver-independent async operation interface for future adapters."""

    contract_version: str

    async def read_page(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        query: ConnectorRequest,
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult: ...


def validate_contract_version(version: str) -> None:
    """Accept compatible 1.x implementations and reject unknown major versions."""

    try:
        major, minor = (int(part) for part in version.split(".", maxsplit=1))
    except (ValueError, TypeError):
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
    if major != 1 or minor < 0:
        raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)


def validate_read_context(
    source: SourceIdentity,
    *,
    scope: TenantScope,
    source_revision: int,
    engine: str,
    engine_mismatch_code: ConnectorErrorCode = ConnectorErrorCode.UNSUPPORTED_CAPABILITY,
) -> None:
    """Reject malformed or mismatched source context before adapter work."""

    if not isinstance(scope, TenantScope) or type(scope.tenant_id) is not UUID:
        raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
    if not isinstance(scope.subject, str) or not scope.subject.strip():
        raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
    if type(source) is not SourceIdentity:
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
    try:
        validated_source = SourceIdentity.model_validate(source.model_dump(), strict=True)
    except (TypeError, ValueError):
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
    if validated_source.engine != engine or validated_source.read_only is not True:
        raise ConnectorError(engine_mismatch_code)
    if type(source_revision) is not int or source_revision < 1:
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)


def validate_result(result: OperationResult, limits: ConnectorLimits) -> None:
    """Validate adapter accounting against the caller's row/page/byte ceilings."""

    if result.row_count < 0 or result.result_bytes < 0 or result.row_count != len(result.rows):
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
    if result.row_count > min(limits.max_rows, limits.page_size):
        raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
    if result.result_bytes > limits.max_result_bytes:
        raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
