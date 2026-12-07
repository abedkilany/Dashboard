"""Connector contract behavior coverage; authored only, execution NOT_RUN."""

import asyncio
from contextlib import ExitStack
from uuid import UUID

import pytest
from pydantic import ValidationError
from dashboard_api.security.tenant_authorization import TenantScope

from dashboard_api.connectors import (
    CONNECTOR_CONTRACT_VERSION,
    ConnectorCapabilities,
    ConnectorError,
    ConnectorErrorCode,
    ConnectorOperation,
    ConnectorLimits,
    MetadataColumn,
    MetadataDiscoveryRequest,
    MetadataLogicalType,
    MetadataObjectType,
    FailureKind,
    OperationResult,
    PoolConfig,
    SourceIdentity,
    map_failure,
    require_capabilities,
    validate_contract_version,
    validate_result,
)


def test_contract_version_accepts_current_and_compatible_minor_versions() -> None:
    assert CONNECTOR_CONTRACT_VERSION == "1.0"
    validate_contract_version("1.0")
    validate_contract_version("1.7")


@pytest.mark.parametrize("version", ["2.0", "0.9", "bad", "1.2.3", "1.-1"])
def test_contract_version_rejects_unknown_or_malformed_versions(version: str) -> None:
    with pytest.raises(ConnectorError) as failure:
        validate_contract_version(version)

    assert failure.value.code in {
        ConnectorErrorCode.INVALID_REQUEST,
        ConnectorErrorCode.UNSUPPORTED_CAPABILITY,
    }


def test_connector_error_propagates_through_context_manager_without_traceback_failure() -> None:
    error = ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)

    with pytest.raises(ConnectorError) as failure:
        with ExitStack() as stack:
            stack.callback(lambda: None)
            raise error

    assert failure.value is error
    assert failure.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED


def test_source_identity_keeps_credentials_as_opaque_secret_reference() -> None:
    identity = SourceIdentity(
        source_id="warehouse-prod",
        engine="postgresql",
        secret_ref="secret://sources/warehouse-prod",
    )

    assert identity.read_only is True
    assert identity.secret_ref.startswith("secret://")
    with pytest.raises(ValidationError):
        SourceIdentity(
            source_id="warehouse-prod",
            engine="postgresql",
            secret_ref="postgresql://user:password@host/db",
        )
    with pytest.raises(ValidationError):
        SourceIdentity(
            source_id="warehouse-prod",
            engine="postgresql",
            secret_ref="secret://sources/db",
            password="raw-secret",
        )
    with pytest.raises(ValueError, match="read-only"):
        SourceIdentity(
            source_id="warehouse-prod",
            engine="postgresql",
            secret_ref="secret://sources/db",
            read_only=False,
        )
    with pytest.raises(ValueError, match="read-only"):
        SourceIdentity(
            source_id="warehouse-prod",
            engine="postgresql",
            secret_ref="secret://sources/db",
            read_only=1,
        )


def test_source_identity_accepts_omitted_and_explicit_true_read_only_values() -> None:
    base = {
        "source_id": "warehouse-prod",
        "engine": "postgresql",
        "secret_ref": "secret://sources/db",
    }

    assert SourceIdentity(**base).read_only is True
    assert SourceIdentity(**base, read_only=True).read_only is True


def test_limits_accept_ceiling_and_smaller_values() -> None:
    assert ConnectorLimits().deadline_seconds == 10
    assert ConnectorLimits().max_rows == 10_000
    assert ConnectorLimits().max_result_bytes == 10 * 1024 * 1024
    assert ConnectorLimits().page_size == 1_000
    assert ConnectorLimits(deadline_seconds=2, max_rows=250, page_size=20)


def test_normalized_metadata_column_contract_preserves_identity_and_capability() -> None:
    column = MetadataColumn(
        schema_name="sales",
        object_name="orders_view",
        object_type=MetadataObjectType.VIEW,
        column_name="total",
        ordinal_position=1,
        native_type="numeric(12,2)",
        logical_type=MetadataLogicalType.DECIMAL,
        nullable=True,
        row_query_supported=False,
    )

    assert column.object_type is MetadataObjectType.VIEW
    assert column.logical_type is MetadataLogicalType.DECIMAL
    assert column.native_type == "numeric(12,2)"
    assert not column.row_query_supported

    with pytest.raises(ValidationError):
        MetadataColumn(
            schema_name="sales",
            object_name="orders_view",
            object_type="unknown relation",
            column_name="total",
            ordinal_position=0,
            native_type="numeric(12,2)",
            logical_type="decimal",
            nullable=True,
            row_query_supported=False,
        )


@pytest.mark.parametrize(
    "override",
    [
        {"deadline_seconds": 10.01},
        {"max_rows": 10_001},
        {"max_result_bytes": 10 * 1024 * 1024 + 1},
        {"page_size": 1_001},
        {"page_size": 0},
    ],
)
def test_limits_reject_values_outside_hard_boundaries(override: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ConnectorLimits(**override)


def test_result_validation_enforces_page_rows_and_bytes() -> None:
    limits = ConnectorLimits(page_size=2, max_result_bytes=8)
    validate_result(OperationResult(rows=({}, {}), row_count=2, result_bytes=8), limits)

    with pytest.raises(ConnectorError) as too_many:
        validate_result(OperationResult(rows=({}, {}, {}), row_count=3, result_bytes=1), limits)
    assert too_many.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED
    with pytest.raises(ConnectorError) as too_large:
        validate_result(OperationResult(rows=({},), row_count=1, result_bytes=9), limits)
    assert too_large.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED
    with pytest.raises(ConnectorError) as inconsistent:
        validate_result(OperationResult(rows=({},), row_count=2, result_bytes=1), limits)
    assert inconsistent.value.code is ConnectorErrorCode.INVALID_REQUEST


def test_pool_configuration_is_bounded_and_nonzero() -> None:
    assert PoolConfig(max_concurrency=32, pool_size=16, max_overflow=16)
    with pytest.raises(ValidationError):
        PoolConfig(max_concurrency=33)
    with pytest.raises(ValidationError):
        PoolConfig(pool_size=0)


def test_capability_requirements_fail_closed_for_missing_and_unknown_features() -> None:
    capabilities = ConnectorCapabilities(read_only=True, query=True)
    require_capabilities(capabilities, ["read_only"])

    with pytest.raises(ConnectorError) as missing:
        require_capabilities(capabilities, ["read_only", "incremental_sync"])
    assert missing.value.code is ConnectorErrorCode.UNSUPPORTED_CAPABILITY
    assert missing.value.details == {"capabilities": ["incremental_sync"]}

    with pytest.raises(ConnectorError) as unknown:
        require_capabilities(capabilities, ["magic_feature"])
    assert unknown.value.details == {"capabilities": ["magic_feature"]}


@pytest.mark.parametrize(
    ("kind", "code", "retryable"),
    [
        (FailureKind.AUTHENTICATION, ConnectorErrorCode.AUTHENTICATION_FAILED, False),
        (FailureKind.PERMISSION, ConnectorErrorCode.PERMISSION_DENIED, False),
        (FailureKind.SOURCE_UNAVAILABLE, ConnectorErrorCode.SOURCE_UNAVAILABLE, True),
        (FailureKind.DEADLINE, ConnectorErrorCode.DEADLINE_EXCEEDED, True),
        (FailureKind.SCHEMA_CHANGED, ConnectorErrorCode.SCHEMA_CHANGED, False),
    ],
)
def test_failure_mapping_is_stable_and_does_not_expose_diagnostics(
    kind: FailureKind, code: ConnectorErrorCode, retryable: bool
) -> None:
    failure = map_failure(kind)

    assert failure.code is code
    assert failure.retryable is retryable
    assert str(failure) == code.value


def test_cancellation_contract_preserves_cancellation_signal() -> None:
    class CancelledRead:
        contract_version = "1.0"

        async def read_page(
            self,
            source: SourceIdentity,
            *,
            scope: TenantScope,
            source_revision: int,
            query: MetadataDiscoveryRequest,
            page_token: str | None,
            limits: ConnectorLimits,
        ) -> OperationResult:
            raise asyncio.CancelledError

    operation: ConnectorOperation = CancelledRead()
    source = SourceIdentity(
        source_id="synthetic",
        engine="postgresql",
        secret_ref="secret://test/source",
    )

    async def read() -> None:
        await operation.read_page(
            source,
            scope=TenantScope(UUID("00000000-0000-0000-0000-000000000001"), "synthetic"),
            source_revision=1,
            query=MetadataDiscoveryRequest(),
            page_token=None,
            limits=ConnectorLimits(),
        )

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(read())
