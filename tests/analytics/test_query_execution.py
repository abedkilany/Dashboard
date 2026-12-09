"""Synthetic behavior cases for bounded analytics query execution; NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import pytest

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    AnalyticsQuery,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    AuthorizationDenied,
    ContractViolation,
    ContractViolationCode,
    QueryIssue,
    SortField,
    OrderDirection,
    StoredAnalyticsRow,
)
from dashboard_api.analytics.query import (
    BoundedAnalyticsQueryService,
    QueryCursorCodec,
    QueryExecutionCode,
    QueryExecutionError,
)
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_A = TenantScope(tenant_id=UUID(int=101), subject="synthetic-analyst-a")
TENANT_B = TenantScope(tenant_id=UUID(int=202), subject="synthetic-analyst-b")
DATASET = AnalyticsDataset(
    dataset_id="dataset-synthetic",
    source_id="source-synthetic",
    source_revision=4,
    dataset_revision=9,
)
NOW = datetime(2026, 12, 5, 19, 0, tzinfo=timezone.utc)


class FakeAuthorization:
    def __init__(self, *, denied: bool = False, scope: TenantScope = TENANT_A):
        self.denied = denied
        self.scope = scope
        self.calls = []

    async def authorize(self, *, scope, dataset, action, control):
        self.calls.append((scope, dataset, action))
        if self.denied or scope != self.scope:
            raise AuthorizationDenied("denied")
        return AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({AccessAction.QUERY}),
            grant_id="grant-synthetic-stable",
            authorization_revision=3,
        )


class FakeExecutor:
    def __init__(self, *pages):
        self.pages = list(pages)
        self.requests = []
        self.cancelled = False
        self.started = asyncio.Event()
        self.never = asyncio.Event()
        self.release = asyncio.Event()
        self.finished = asyncio.Event()
        self.suppress_cancellation = False
        self.fail = None

    async def execute(self, *, scope, grant, request, control):
        self.requests.append(request)
        self.started.set()
        if self.fail is not None:
            raise self.fail
        if self.never.is_set():
            try:
                await self.release.wait()
            except asyncio.CancelledError:
                self.cancelled = True
                if not self.suppress_cancellation:
                    raise
                await self.release.wait()
        try:
            return self.pages.pop(0)
        finally:
            self.finished.set()


class MultiTenantAuthorization:
    async def authorize(self, *, scope, dataset, action, control):
        if scope not in {TENANT_A, TENANT_B}:
            raise AuthorizationDenied("denied")
        return AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({AccessAction.QUERY}),
            grant_id=f"grant-{scope.tenant_id}",
            authorization_revision=3,
        )


def limits(**overrides):
    values = {
        "deadline_seconds": 1.0,
        "max_rows": 3,
        "max_bytes": 4096,
        "max_page_size": 2,
        "max_fields": 2,
        "max_filters": 1,
    }
    values.update(overrides)
    return AnalyticsOperationLimits(**values)


def control(signal=None, **limit_overrides):
    return AnalyticsOperationControl(
        limits=limits(**limit_overrides),
        cancellation=signal or asyncio.Event(),
    )


def request(*, cursor=None, page_size=2, field_ids=("metric-a", "metric-b"), order_by=None, dataset=DATASET):
    return AnalyticsQuery(
        dataset=dataset,
        field_ids=field_ids,
        order_by=(SortField(field_id="metric-a", direction=OrderDirection.ASC),) if order_by is None else order_by,
        page_size=page_size,
        cursor=cursor,
    )


def row(row_id, *, value=0, second_state=AnalyticsValueState.NULL):
    return StoredAnalyticsRow(
        row_id=row_id,
        fields=(
            AnalyticsFieldValue(field_id="metric-a", cell=AnalyticsCell.present(value)),
            AnalyticsFieldValue(field_id="metric-b", cell=AnalyticsCell(state=second_state)),
        ),
    )


def page(*, rows=(), cursor=None, status=AnalyticsQueryStatus.COMPLETE, issues=(), dataset=DATASET):
    result = AnalyticsQueryPage(
        dataset=dataset,
        columns=("metric-a", "metric-b"),
        rows=rows,
        status=status,
        issues=issues,
        next_cursor=cursor,
        encoded_bytes=0,
        as_of=NOW,
    )
    return result.model_copy(update={"encoded_bytes": result.canonical_payload_bytes()})


def service(
    executor,
    *,
    authorization=None,
    clock=lambda: 1_800_000_000,
    max_concurrent_per_tenant=2,
    max_concurrent_per_source=2,
    max_concurrent_total=16,
    cancellation_grace_seconds=0.1,
):
    return BoundedAnalyticsQueryService(
        authorization=authorization or FakeAuthorization(),
        executor=executor,
        cursors=QueryCursorCodec(key=b"synthetic-query-cursor-key-32-bytes!!", clock=clock),
        max_concurrent_per_tenant=max_concurrent_per_tenant,
        max_concurrent_per_source=max_concurrent_per_source,
        max_concurrent_total=max_concurrent_total,
        cancellation_grace_seconds=cancellation_grace_seconds,
    )


def test_query_returns_explicit_page_and_signed_context_bound_continuation():
    first = page(rows=(row("row-1", value=0), row("row-2", value=8)), cursor="synthetic-store-position-2")
    second = page(rows=(row("row-3", value=12, second_state=AnalyticsValueState.MISSING),))
    executor = FakeExecutor(first, second)
    query_service = service(executor)

    async def scenario():
        first_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert first_result.rows[0].fields[0].cell.state is AnalyticsValueState.VALUE
        assert first_result.rows[0].fields[0].cell.value == 0
        assert first_result.rows[0].fields[1].cell.state is AnalyticsValueState.NULL
        assert first_result.next_cursor is not None
        assert first_result.next_cursor != "synthetic-store-position-2"

        second_result = await query_service.execute_page(
            scope=TENANT_A,
            request=request(cursor=first_result.next_cursor),
            control=control(),
        )
        assert [item.row_id for item in second_result.rows] == ["row-3"]
        assert second_result.rows[0].fields[1].cell.state is AnalyticsValueState.MISSING
        assert second_result.next_cursor is None
        assert executor.requests[1].cursor == "synthetic-store-position-2"

    asyncio.run(scenario())


def test_authorization_denial_does_not_dispatch_query():
    executor = FakeExecutor(page(rows=(row("row-1"),)))
    authorization = FakeAuthorization(denied=True)
    query_service = service(executor, authorization=authorization)

    async def scenario():
        with pytest.raises(AuthorizationDenied):
            await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert authorization.calls
        assert executor.requests == []

    asyncio.run(scenario())


def test_revocation_during_execution_prevents_returning_fetched_rows():
    class RevokesAfterDispatch(FakeAuthorization):
        async def authorize(self, *, scope, dataset, action, control):
            self.calls.append((scope, dataset, action))
            revision = 3 if len(self.calls) == 1 else 4
            return AccessGrant(
                scope=scope,
                dataset=dataset,
                actions=frozenset({AccessAction.QUERY}),
                grant_id=f"grant-rev-{revision}",
                authorization_revision=revision,
            )

    executor = FakeExecutor(page(rows=(row("row-private"),)))
    authorization = RevokesAfterDispatch()
    query_service = service(executor, authorization=authorization)

    async def scenario():
        with pytest.raises(AuthorizationDenied):
            await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert len(authorization.calls) == 2
        assert len(executor.requests) == 1

    asyncio.run(scenario())


@pytest.mark.parametrize("cursor_change", ["tamper", "query", "page_size", "tenant"])
def test_cursor_replay_or_context_mismatch_fails_before_storage(cursor_change):
    first_executor = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
    first_service = service(first_executor)

    async def scenario():
        first_page = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
        cursor = first_page.next_cursor
        assert cursor
        scope = TENANT_A
        next_request = request(cursor=cursor)
        if cursor_change == "tamper":
            version, payload, signature = cursor.split(".")
            changed_payload = ("A" if payload[0] != "A" else "B") + payload[1:]
            next_request = request(cursor=f"{version}.{changed_payload}.{signature}")
        elif cursor_change == "query":
            next_request = request(
                cursor=cursor,
                order_by=(SortField(field_id="metric-b", direction=OrderDirection.ASC),),
            )
        elif cursor_change == "page_size":
            next_request = request(cursor=cursor, page_size=1)
        else:
            scope = TENANT_B
        replay_executor = FakeExecutor(page(rows=(row("row-2"),)))
        replay_service = service(replay_executor, authorization=FakeAuthorization(scope=scope))
        with pytest.raises(QueryExecutionError) as raised:
            await replay_service.execute_page(scope=scope, request=next_request, control=control())
        assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
        assert replay_executor.requests == []

    asyncio.run(scenario())


def test_expired_cursor_is_rejected_after_fresh_authorization():
    initial = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
    initial_service = service(initial, clock=lambda: 100)

    async def scenario():
        result = await initial_service.execute_page(scope=TENANT_A, request=request(), control=control())
        expired_service = service(FakeExecutor(page(rows=(row("row-2"),))), clock=lambda: 1000)
        with pytest.raises(QueryExecutionError) as raised:
            await expired_service.execute_page(
                scope=TENANT_A,
                request=request(cursor=result.next_cursor),
                control=control(),
            )
        assert raised.value.code is QueryExecutionCode.INVALID_CURSOR

    asyncio.run(scenario())


def test_authorization_revision_change_invalidates_existing_cursor():
    first_service = service(FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor")))

    class NewGrantAuthorization(FakeAuthorization):
        async def authorize(self, *, scope, dataset, action, control):
            self.calls.append((scope, dataset, action))
            return AccessGrant(
                scope=scope,
                dataset=dataset,
                actions=frozenset({AccessAction.QUERY}),
                grant_id="grant-synthetic-stable",
                authorization_revision=4,
            )

    async def scenario():
        result = await first_service.execute_page(scope=TENANT_A, request=request(), control=control())
        executor = FakeExecutor(page(rows=(row("row-2"),)))
        next_service = service(executor, authorization=NewGrantAuthorization())
        with pytest.raises(QueryExecutionError) as raised:
            await next_service.execute_page(
                scope=TENANT_A,
                request=request(cursor=result.next_cursor),
                control=control(),
            )
        assert raised.value.code is QueryExecutionCode.INVALID_CURSOR
        assert executor.requests == []

    asyncio.run(scenario())


def test_provider_cannot_return_wrong_dataset_or_exceed_row_page_bounds():
    wrong_dataset = DATASET.model_copy(update={"source_revision": 5})
    mismatch_service = service(FakeExecutor(page(rows=(row("row-1"),), dataset=wrong_dataset)))
    oversized_service = service(FakeExecutor(page(rows=(row("a"), row("b"), row("c")))))

    async def scenario():
        with pytest.raises(ContractViolation) as mismatch:
            await mismatch_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert mismatch.value.code is ContractViolationCode.RESOURCE_MISMATCH
        with pytest.raises(ContractViolation) as oversized:
            await oversized_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert oversized.value.code is ContractViolationCode.RESULT_LIMIT

    asyncio.run(scenario())


def test_cumulative_row_cap_fails_explicitly_instead_of_dropping_continuation():
    executor = FakeExecutor(
        page(rows=(row("row-1"), row("row-2")), cursor="storage-cursor-2"),
        page(rows=(row("row-3"), row("row-4"))),
    )
    query_service = service(executor)

    async def scenario():
        first_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        with pytest.raises(ContractViolation) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(cursor=first_result.next_cursor),
                control=control(),
            )
        assert raised.value.code is ContractViolationCode.RESULT_LIMIT

    asyncio.run(scenario())


def test_page_with_continuation_requires_deterministic_sort_order():
    executor = FakeExecutor(page(rows=(row("row-1"),), cursor="storage-cursor"))
    query_service = service(executor)

    async def scenario():
        with pytest.raises(QueryExecutionError) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(order_by=()),
                control=control(),
            )
        assert raised.value.code is QueryExecutionCode.ORDER_REQUIRED

    asyncio.run(scenario())


@pytest.mark.parametrize("rows", [(), (row("row-1"),)])
def test_continuation_must_advance_and_include_progress(rows):
    executor = FakeExecutor(page(rows=rows, cursor="storage-cursor"))
    query_service = service(executor)

    async def scenario():
        # Use a genuinely signed cursor from a previous page so the service
        # can compare the provider continuation with its prior position.
        first_executor = FakeExecutor(page(rows=(row("seed"),), cursor="storage-cursor"))
        seed_service = service(first_executor)
        seed = await seed_service.execute_page(scope=TENANT_A, request=request(), control=control())
        executor.pages[0] = page(rows=rows, cursor="storage-cursor")
        with pytest.raises(ContractViolation) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(cursor=seed.next_cursor),
                control=control(),
            )
        assert raised.value.code is ContractViolationCode.RESULT_SHAPE

    asyncio.run(scenario())


def test_final_signed_cursor_bytes_are_counted_against_response_limit():
    executor = FakeExecutor(page(rows=(row("row-1"),), cursor="store-cursor"))
    query_service = service(executor)

    async def scenario():
        with pytest.raises(ContractViolation) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(),
                control=control(max_bytes=700),
            )
        assert raised.value.code is ContractViolationCode.RESULT_LIMIT

    asyncio.run(scenario())


def test_stale_partial_and_unavailable_states_are_preserved():
    partial_row = StoredAnalyticsRow(
        row_id="row-stale",
        fields=(
            AnalyticsFieldValue(field_id="metric-a", cell=AnalyticsCell.present(4)),
            AnalyticsFieldValue(
                field_id="metric-b",
                cell=AnalyticsCell(
                    state=AnalyticsValueState.STALE,
                    value=5,
                    issue=QueryIssue.SOURCE_STALE,
                    observed_at=datetime(2026, 12, 4, tzinfo=timezone.utc),
                ),
            ),
        ),
    )
    partial = page(rows=(partial_row,), status=AnalyticsQueryStatus.PARTIAL, issues=(QueryIssue.SOURCE_STALE,))
    unavailable = page(status=AnalyticsQueryStatus.UNAVAILABLE, issues=(QueryIssue.SOURCE_UNAVAILABLE,))
    query_service = service(FakeExecutor(partial, unavailable))

    async def scenario():
        partial_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert partial_result.status is AnalyticsQueryStatus.PARTIAL
        assert partial_result.issues == (QueryIssue.SOURCE_STALE,)
        unavailable_result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert unavailable_result.status is AnalyticsQueryStatus.UNAVAILABLE
        assert unavailable_result.issues == (QueryIssue.SOURCE_UNAVAILABLE,)
        assert unavailable_result.rows == ()

    asyncio.run(scenario())


def test_timeout_cancels_storage_and_returns_stable_deadline_error():
    executor = FakeExecutor()
    executor.never.set()
    query_service = service(executor)

    async def scenario():
        with pytest.raises(QueryExecutionError) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(),
                control=control(deadline_seconds=0.01),
            )
        assert raised.value.code is QueryExecutionCode.DEADLINE_EXCEEDED
        assert executor.cancelled

    asyncio.run(scenario())


def test_nonsettling_executor_is_fenced_and_holds_its_slot_until_settlement():
    executor = FakeExecutor(page(rows=(row("late-row"),)))
    executor.never.set()
    executor.suppress_cancellation = True
    authorization = FakeAuthorization()
    query_service = service(
        executor,
        authorization=authorization,
        max_concurrent_per_tenant=1,
        max_concurrent_per_source=1,
        max_concurrent_total=1,
        cancellation_grace_seconds=0.01,
    )

    async def scenario():
        with pytest.raises(QueryExecutionError) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(),
                control=control(deadline_seconds=0.01),
            )
        assert raised.value.code is QueryExecutionCode.CANCELLATION_UNSETTLED
        assert executor.cancelled

        with pytest.raises(QueryExecutionError) as capacity:
            await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert capacity.value.code is QueryExecutionCode.CONCURRENCY_LIMIT

        executor.release.set()
        await executor.finished.wait()
        await asyncio.sleep(0)
        executor.never.clear()
        executor.pages.append(page(rows=(row("after-settlement"),)))
        recovered = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert [item.row_id for item in recovered.rows] == ["after-settlement"]

    asyncio.run(scenario())


def test_caller_cancellation_of_nonsettling_executor_returns_promptly_and_keeps_slot():
    executor = FakeExecutor(page(rows=(row("late-row"),)))
    executor.never.set()
    executor.suppress_cancellation = True
    query_service = service(
        executor,
        max_concurrent_per_tenant=1,
        max_concurrent_per_source=1,
        max_concurrent_total=1,
        cancellation_grace_seconds=0.01,
    )

    async def scenario():
        operation = asyncio.create_task(
            query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        )
        await executor.started.wait()
        operation.cancel()
        with pytest.raises(asyncio.CancelledError):
            await operation
        assert executor.cancelled
        with pytest.raises(QueryExecutionError) as capacity:
            await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert capacity.value.code is QueryExecutionCode.CONCURRENCY_LIMIT

        executor.release.set()
        await executor.finished.wait()
        await asyncio.sleep(0)
        executor.never.clear()
        executor.pages.append(page(rows=(row("after-caller-cancel"),)))
        recovered = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert [item.row_id for item in recovered.rows] == ["after-caller-cancel"]

    asyncio.run(scenario())


def test_authorization_timeout_fails_closed_without_query_dispatch():
    class HangingAuthorization(FakeAuthorization):
        def __init__(self):
            super().__init__()
            self.cancelled = False

        async def authorize(self, *, scope, dataset, action, control):
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                self.cancelled = True
                raise

    executor = FakeExecutor(page(rows=(row("row-1"),)))
    authorization = HangingAuthorization()
    query_service = service(executor, authorization=authorization)

    async def scenario():
        with pytest.raises(QueryExecutionError) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(),
                control=control(deadline_seconds=0.01),
            )
        assert raised.value.code is QueryExecutionCode.DEADLINE_EXCEEDED
        assert authorization.cancelled
        assert executor.requests == []

    asyncio.run(scenario())


def test_caller_cancellation_cancels_storage_and_never_returns_partial_success():
    executor = FakeExecutor()
    executor.never.set()
    query_service = service(executor)

    async def scenario():
        task = asyncio.create_task(
            query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        )
        await executor.started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert executor.cancelled

    asyncio.run(scenario())


def test_operation_cancellation_signal_cancels_storage():
    executor = FakeExecutor()
    executor.never.set()
    query_service = service(executor)
    signal = asyncio.Event()

    async def scenario():
        task = asyncio.create_task(
            query_service.execute_page(
                scope=TENANT_A,
                request=request(),
                control=control(signal=signal),
            )
        )
        await executor.started.wait()
        signal.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert executor.cancelled

    asyncio.run(scenario())


@pytest.mark.parametrize(
    ("per_tenant", "per_source", "total", "second_source"),
    [
        (1, 2, 4, "source-other"),
        (2, 1, 4, "source-synthetic"),
        (2, 2, 1, "source-other"),
    ],
)
def test_concurrency_limits_reject_without_queue_and_release_slots(
    per_tenant,
    per_source,
    total,
    second_source,
):
    executor = FakeExecutor(page(rows=(row("row-1"),)))
    executor.never.set()
    authorization = FakeAuthorization()
    query_service = service(
        executor,
        authorization=authorization,
        max_concurrent_per_tenant=per_tenant,
        max_concurrent_per_source=per_source,
        max_concurrent_total=total,
    )

    async def scenario():
        first = asyncio.create_task(
            query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        )
        await executor.started.wait()
        other_dataset = DATASET.model_copy(update={"source_id": second_source})
        with pytest.raises(QueryExecutionError) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(dataset=other_dataset),
                control=control(),
            )
        assert raised.value.code is QueryExecutionCode.CONCURRENCY_LIMIT
        assert len(authorization.calls) == 1

        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        executor.never.clear()
        result = await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert [item.row_id for item in result.rows] == ["row-1"]

    asyncio.run(scenario())


def test_source_admission_key_is_tenant_scoped_when_source_ids_collide():
    class TenantGatedExecutor:
        def __init__(self):
            self.tenant_a_started = asyncio.Event()
            self.tenant_a_release = asyncio.Event()
            self.tenant_a_finished = False

        async def execute(self, *, scope, grant, request, control):
            if scope == TENANT_A:
                self.tenant_a_started.set()
                await self.tenant_a_release.wait()
                self.tenant_a_finished = True
                return page(rows=(row("tenant-a-row"),), dataset=request.dataset)
            return page(rows=(row("tenant-b-row"),), dataset=request.dataset)

    executor = TenantGatedExecutor()
    query_service = service(
        executor,
        authorization=MultiTenantAuthorization(),
        max_concurrent_per_tenant=1,
        max_concurrent_per_source=1,
        max_concurrent_total=2,
    )
    tenant_b_dataset = DATASET.model_copy(update={"dataset_id": "dataset-b-synthetic"})

    async def scenario():
        tenant_a_call = asyncio.create_task(
            query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        )
        await executor.tenant_a_started.wait()

        # Both tenants deliberately use the same source ID. Tenant A's active
        # slot must not consume tenant B's source-scoped admission capacity.
        tenant_b_result = await query_service.execute_page(
            scope=TENANT_B,
            request=request(dataset=tenant_b_dataset),
            control=control(),
        )
        assert [item.row_id for item in tenant_b_result.rows] == ["tenant-b-row"]
        assert not executor.tenant_a_finished

        executor.tenant_a_release.set()
        tenant_a_result = await tenant_a_call
        assert [item.row_id for item in tenant_a_result.rows] == ["tenant-a-row"]

    asyncio.run(scenario())


def test_executor_exception_is_sanitized_from_public_error():
    executor = FakeExecutor()
    executor.fail = RuntimeError("secret://private diagnostic")
    query_service = service(executor)

    async def scenario():
        with pytest.raises(QueryExecutionError) as raised:
            await query_service.execute_page(scope=TENANT_A, request=request(), control=control())
        assert raised.value.code is QueryExecutionCode.EXECUTION_UNAVAILABLE
        assert "private diagnostic" not in str(raised.value)

    asyncio.run(scenario())


def test_forged_operation_limits_fail_closed_before_authorization():
    executor = FakeExecutor(page(rows=(row("row-1"),)))
    authorization = FakeAuthorization()
    query_service = service(executor, authorization=authorization)
    forged = AnalyticsOperationLimits.model_construct(
        deadline_seconds=10.0,
        max_rows=10_001,
        max_bytes=4096,
        max_page_size=2,
        max_fields=2,
        max_filters=1,
    )

    async def scenario():
        with pytest.raises(ContractViolation) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(),
                control=AnalyticsOperationControl(limits=forged, cancellation=asyncio.Event()),
            )
        assert raised.value.code is ContractViolationCode.REQUEST_LIMIT
        assert authorization.calls == []
        assert executor.requests == []

    asyncio.run(scenario())


def test_malformed_cancellation_signal_fails_closed_before_authorization():
    class MalformedSignal:
        def is_set(self):
            return 1

    executor = FakeExecutor(page(rows=(row("row-1"),)))
    authorization = FakeAuthorization()
    query_service = service(executor, authorization=authorization)

    async def scenario():
        with pytest.raises(ContractViolation) as raised:
            await query_service.execute_page(
                scope=TENANT_A,
                request=request(),
                control=AnalyticsOperationControl(
                    limits=limits(), cancellation=MalformedSignal()
                ),
            )
        assert raised.value.code is ContractViolationCode.REQUEST_LIMIT
        assert authorization.calls == []
        assert executor.requests == []

    asyncio.run(scenario())
