"""Fail-closed validation for synchronization operation controls."""

from dashboard_api.analytics.contracts import (
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    ContractViolation,
    ContractViolationCode,
)


def validate_sync_control(control: object) -> AnalyticsOperationControl:
    """Return a revalidated control before the coordinator uses any field.

    Revalidating model instances closes the ``model_construct`` escape hatch;
    reconstructed limits retain the inherited 10s/10,000/10 MiB/1,000 ceilings.
    """

    if type(control) is not AnalyticsOperationControl:
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)
    try:
        limits = control.limits
        if type(limits) is not AnalyticsOperationLimits:
            raise TypeError
        validated_limits = AnalyticsOperationLimits.model_validate(
            limits.model_dump(), strict=True
        )
        cancellation = control.cancellation
        is_set = getattr(cancellation, "is_set", None)
        if not callable(is_set) or type(is_set()) is not bool:
            raise TypeError
        return AnalyticsOperationControl(
            limits=validated_limits,
            cancellation=cancellation,
        )
    except Exception:
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT) from None
