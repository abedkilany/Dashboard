"""Entry-time sync control bounds; authored only, NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import pytest

from dashboard_api.analytics.contracts import (
    AccessGrant,
    AnalyticsDataset,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    ContractViolation,
    ContractViolationCode,
)
from dashboard_api.analytics.sync import IncrementalSync
from dashboard_api.analytics.sync_limits import validate_sync_control
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=31), subject="synthetic-limit-user")
DATASET = AnalyticsDataset(
    dataset_id="dataset-limit",
    source_id="source-limit",
    source_revision=1,
    dataset_revision=0,
)


def limits(**overrides: object) -> AnalyticsOperationLimits:
    values: dict[str, object] = {
        "deadline_seconds": 2.0,
        "max_rows": 100,
        "max_bytes": 4_096,
        "max_page_size": 10,
        "max_fields": 3,
        "max_filters": 1,
    }
    values.update(overrides)
    return AnalyticsOperationLimits(**values)


def operation_control(
    operation_limits: AnalyticsOperationLimits | object | None = None,
    cancellation: object | None = None,
) -> AnalyticsOperationControl:
    return AnalyticsOperationControl(
        limits=limits() if operation_limits is None else operation_limits,
        cancellation=asyncio.Event() if cancellation is None else cancellation,
    )


class NeverAuthorization:
    calls = 0

    async def authorize(self, **kwargs) -> AccessGrant:
        self.calls += 1
        raise AssertionError("invalid control reached authorization")


class NeverSource:
    calls = 0

    async def read_changes(self, **kwargs):
        self.calls += 1
        raise AssertionError("invalid control reached source")


class NeverStorage:
    calls = 0

    async def load_checkpoint(self, **kwargs):
        self.calls += 1
        raise AssertionError("invalid control reached checkpoint storage")

    async def commit_batch(self, **kwargs):
        self.calls += 1
        raise AssertionError("invalid control reached destination storage")


def coordinator():
    authorization = NeverAuthorization()
    source = NeverSource()
    storage = NeverStorage()
    return (
        IncrementalSync(
            authorization=authorization,
            source=source,
            storage=storage,
            clock=lambda: datetime(2026, 12, 5, tzinfo=timezone.utc),
        ),
        authorization,
        source,
        storage,
    )


def assert_no_io(authorization, source, storage) -> None:
    assert authorization.calls == 0
    assert source.calls == 0
    assert storage.calls == 0


def test_exact_inherited_limits_are_accepted_without_coordinator_io() -> None:
    exact = AnalyticsOperationLimits(
        deadline_seconds=10.0,
        max_rows=10_000,
        max_bytes=10 * 1024 * 1024,
        max_page_size=1_000,
        max_fields=1,
        max_filters=0,
    )
    validated = validate_sync_control(operation_control(exact))

    assert validated.limits.deadline_seconds == 10.0
    assert validated.limits.max_rows == 10_000
    assert validated.limits.max_bytes == 10 * 1024 * 1024
    assert validated.limits.max_page_size == 1_000

    sync, authorization, source, storage = coordinator()
    assert validate_sync_control(operation_control(exact)).limits == validated.limits
    assert_no_io(authorization, source, storage)


def test_wrong_or_malformed_controls_fail_before_authorization_or_io() -> None:
    malformed_signal = type("BadSignal", (), {"is_set": lambda self: "yes"})()
    candidates = (
        None,
        object(),
        operation_control(operation_limits=object()),
        operation_control(operation_limits=AnalyticsOperationLimits.model_construct()),
        operation_control(cancellation=object()),
        operation_control(cancellation=malformed_signal),
    )

    sync, authorization, source, storage = coordinator()
    for candidate in candidates:
        with pytest.raises(ContractViolation) as failure:
            asyncio.run(sync.run(scope=SCOPE, dataset=DATASET, control=candidate))
        assert failure.value.code is ContractViolationCode.REQUEST_LIMIT
        assert_no_io(authorization, source, storage)


def forged_control(**overrides: object) -> AnalyticsOperationControl:
    values: dict[str, object] = {
        "deadline_seconds": 10.0,
        "max_rows": 10_000,
        "max_bytes": 10 * 1024 * 1024,
        "max_page_size": 1_000,
        "max_fields": 1,
        "max_filters": 0,
    }
    values.update(overrides)
    forged = AnalyticsOperationLimits.model_construct(**values)
    return operation_control(forged)


@pytest.mark.parametrize(
    "override",
    [
        {"deadline_seconds": 10.01},
        {"deadline_seconds": float("inf")},
        {"max_rows": 10_001},
        {"max_bytes": 10 * 1024 * 1024 + 1},
        {"max_page_size": 1_001},
        {"max_page_size": 1_000, "max_rows": 999},
        {"max_fields": 0},
        {"max_filters": -1},
    ],
)
def test_model_construct_cannot_bypass_any_operation_limit(override: dict[str, object]) -> None:
    sync, authorization, source, storage = coordinator()

    with pytest.raises(ContractViolation) as failure:
        asyncio.run(
            sync.run(
                scope=SCOPE,
                dataset=DATASET,
                control=forged_control(**override),
            )
        )

    assert failure.value.code is ContractViolationCode.REQUEST_LIMIT
    assert_no_io(authorization, source, storage)
