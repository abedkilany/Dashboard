"""Versioned, driver-independent contracts for read-only source connectors."""

from .capabilities import ConnectorCapabilities, require_capabilities
from .contract import (
    CONNECTOR_CONTRACT_VERSION,
    ConnectorError,
    ConnectorErrorCode,
    ConnectorOperation,
    FailureKind,
    OperationResult,
    SourceIdentity,
    map_failure,
    validate_contract_version,
    validate_result,
)
from .limits import ConnectorLimits, PoolConfig
from .source_lifecycle import (
    SourceAction,
    SourceAlreadyExists,
    SourceAuditEvent,
    SourceAuditSink,
    SourceConfiguration,
    SourceConfigurationRepository,
    SourceLifecycle,
    SourceLifecycleError,
    SourceNotFound,
)

__all__ = [
    "CONNECTOR_CONTRACT_VERSION",
    "ConnectorCapabilities",
    "ConnectorError",
    "ConnectorErrorCode",
    "ConnectorLimits",
    "ConnectorOperation",
    "FailureKind",
    "OperationResult",
    "PoolConfig",
    "SourceIdentity",
    "SourceAction",
    "SourceAlreadyExists",
    "SourceAuditEvent",
    "SourceAuditSink",
    "SourceConfiguration",
    "SourceConfigurationRepository",
    "SourceLifecycle",
    "SourceLifecycleError",
    "SourceNotFound",
    "map_failure",
    "require_capabilities",
    "validate_contract_version",
    "validate_result",
]
