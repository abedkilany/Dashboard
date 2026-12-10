"""Explicit adapter capability declaration and fail-closed requirements."""

from dataclasses import dataclass
from typing import FrozenSet, Iterable

from .contract import ConnectorError, ConnectorErrorCode


@dataclass(frozen=True)
class ConnectorCapabilities:
    """Features an adapter actually supports; all defaults are deliberately false."""

    read_only: bool = False
    query: bool = False
    pagination: bool = False
    cancellation: bool = False
    discovery: bool = False
    incremental_sync: bool = False


def require_capabilities(
    capabilities: ConnectorCapabilities, required: Iterable[str]
) -> None:
    """Reject missing/unknown requirements instead of silently degrading behavior."""

    requested: FrozenSet[str] = frozenset(required)
    available = frozenset(ConnectorCapabilities.__dataclass_fields__)
    unknown = requested - available
    if unknown:
        raise ConnectorError(
            ConnectorErrorCode.UNSUPPORTED_CAPABILITY,
            details={"capabilities": sorted(unknown)},
        )
    missing = sorted(name for name in requested if not getattr(capabilities, name))
    if missing:
        raise ConnectorError(
            ConnectorErrorCode.UNSUPPORTED_CAPABILITY,
            details={"capabilities": missing},
        )
