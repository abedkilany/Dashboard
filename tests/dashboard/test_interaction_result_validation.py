"""Synthetic query receipt, dataset, projection and row validation cases; NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID

import pytest

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AuthorizationDenied as AnalyticsAuthorizationDenied,
    AggregateField,
    AggregateOperation,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsQuery,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    FieldComparison,
    FilterOperator,
    OrderDirection,
    QueryIssue,
    SortField,
    StoredAnalyticsRow,
)
from dashboard_api.dashboard.interactions import (
    DashboardInteractionDenied,
    DashboardInteractionLimitExceeded,
    DashboardInteractionLimits,
    DashboardInteractionPlan,
    DashboardInteractionRequest,
    DashboardInteractionService,
    DashboardQueryDispatchResult,
    DashboardInteractionUnavailable,
)
from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardRecord,
    DashboardTile,
)
from dashboard_api.security.tenant_authorization import TenantScope

SCOPE = TenantScope(tenant_id=UUID(int=733), subject="synthetic-query-author")
DATASET = AnalyticsDataset(
    dataset_id="dataset.sales",
    source_id="source.erp",
    source_revision=8,
    dataset_revision=12,
)
NOW = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)


def grant(*, scope=SCOPE, dataset=DATASET, actions=frozenset({AccessAction.QUERY})):
    return AccessGrant(
        scope=scope,
        dataset=dataset,
        actions=actions,
        grant_id="grant.synthetic",
        authorization_revision=5,
    )


def plan(*, group_by=("field.region",), cursor="signed.cursor.in"):
    return DashboardInteractionPlan(
        dashboard_id="dashboard.sales",
        dashboard_revision=4,
        widget_id="tile.orders",
        kpi_id="kpi.orders",
        kpi_version=3,
        semantic_model_id="model.sales",
        semantic_model_revision=7,
        filters=(
            FieldComparison(
                field_id="field.active",
                operator=FilterOperator.EQ,
                operand=True,
            ),
        ),
        group_by=group_by,
        aggregate=AggregateField(
            output_id="dashboard_value",
            operation=AggregateOperation.SUM,
            field_id="field.amount",
        ),
        page_size=10,
        cursor=cursor,
    )


def executed_query(*, selected_plan=None, dataset=DATASET):
    selected_plan = selected_plan or plan()
    return AnalyticsQuery(
        dataset=dataset,
        field_ids=selected_plan.group_by,
        group_by=selected_plan.group_by,
        aggregates=(selected_plan.aggregate,),
        filters=selected_plan.filters,
        order_by=tuple(
            SortField(field_id=field_id, direction=OrderDirection.ASC)
            for field_id in selected_plan.group_by
        ),
        page_size=selected_plan.page_size,
        cursor=selected_plan.cursor,
    )


def row(row_id="row.synthetic", *, fields=None):
    fields = fields or (
        AnalyticsFieldValue(
            field_id="field.region",
            cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value="west"),
        ),
        AnalyticsFieldValue(
            field_id="dashboard_value",
            cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value=12),
        ),
    )
    return StoredAnalyticsRow(row_id=row_id, fields=fields)


def page(
    *,
    dataset=DATASET,
    columns=("field.region", "dashboard_value"),
    rows=(row(),),
    next_cursor="signed.cursor.next",
):
    value = AnalyticsQueryPage(
        dataset=dataset,
        columns=columns,
        rows=rows,
        status=AnalyticsQueryStatus.COMPLETE,
        next_cursor=next_cursor,
        as_of=NOW,
        encoded_bytes=0,
    )
    return value.model_copy(update={"encoded_bytes": value.canonical_payload_bytes()})


def interaction_service():
    service = DashboardInteractionService.__new__(DashboardInteractionService)
    service._limits = DashboardInteractionLimits()
    return service


def validate(receipt, *, selected_plan=None, selected_grant=None):
    selected_plan = selected_plan or plan()
    selected_grant = selected_grant or grant()
    wrapper = DashboardQueryDispatchResult(
        query=receipt.query,
        page=receipt.page,
    )
    return interaction_service()._validate_authorized_page(
        scope=SCOPE,
        plan=selected_plan,
        grant=selected_grant,
        dispatch_result=wrapper,
    )


def valid_receipt(**changes):
    values = {
        "query": executed_query(),
        "page": page(),
    }
    values.update(changes)
    return DashboardQueryDispatchResult(**values)


def test_authorized_query_receipt_preserves_page_state_and_exact_source_revisions():
    selected = page(
        rows=(
            row(
                fields=(
                    AnalyticsFieldValue(
                        field_id="field.region",
                        cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value="west"),
                    ),
                    AnalyticsFieldValue(
                        field_id="dashboard_value",
                        cell=AnalyticsCell(
                            state=AnalyticsValueState.STALE,
                            value=12,
                            observed_at=NOW,
                        ),
                    ),
                )
            ),
        ),
    ).model_copy(update={
        "status": AnalyticsQueryStatus.PARTIAL,
        "issues": (QueryIssue.INCOMPLETE_SOURCE,),
        "encoded_bytes": 0,
    })
    selected = selected.model_copy(update={"encoded_bytes": selected.canonical_payload_bytes()})

    result = validate(valid_receipt(page=selected))

    assert result.dataset == DATASET
    assert result.status is AnalyticsQueryStatus.PARTIAL
    assert result.issues == (QueryIssue.INCOMPLETE_SOURCE,)
    assert result.rows[0].fields[1].cell.state is AnalyticsValueState.STALE


@pytest.mark.parametrize(
    "wrong_dataset",
    [
        DATASET.model_copy(update={"dataset_id": "dataset.other"}),
        DATASET.model_copy(update={"source_id": "source.other"}),
        DATASET.model_copy(update={"source_revision": 9}),
        DATASET.model_copy(update={"dataset_revision": 13}),
    ],
)
def test_page_must_match_the_exact_dataset_and_source_revision_in_query_grant(wrong_dataset):
    with pytest.raises(DashboardInteractionUnavailable):
        validate(valid_receipt(page=page(dataset=wrong_dataset)))


def test_page_and_query_dataset_must_match_current_grant():
    changed = DATASET.model_copy(update={"source_revision": 9})
    receipt = valid_receipt(
        query=executed_query(dataset=changed),
        page=page(dataset=DATASET),
    )

    with pytest.raises(DashboardInteractionUnavailable):
        validate(receipt, selected_grant=grant(dataset=changed))


def test_query_cannot_switch_to_another_granted_dataset_without_matching_semantic_authority():
    changed = DATASET.model_copy(update={"dataset_id": "dataset.unrelated"})
    receipt = valid_receipt(
        query=executed_query(dataset=changed),
        page=page(dataset=changed),
    )

    with pytest.raises(DashboardInteractionDenied):
        validate(receipt)


def test_grant_must_be_currently_bound_to_requesting_tenant_and_query_action():
    for denied_grant in (
        grant(scope=TenantScope(tenant_id=UUID(int=734), subject="other.synthetic")),
        grant(actions=frozenset({AccessAction.READ})),
    ):
        with pytest.raises(DashboardInteractionDenied):
            validate(valid_receipt(), selected_grant=denied_grant)


@pytest.mark.parametrize(
    "columns",
    [
        ("field.region", "dashboard_value", "field.secret"),
        ("field.region",),
        ("dashboard_value", "field.region"),
    ],
)
def test_page_projection_must_equal_ordered_authorized_query_output(columns):
    with pytest.raises(DashboardInteractionUnavailable):
        validate(valid_receipt(page=page(columns=columns)))


def test_query_cannot_add_projection_filter_or_change_order_page_or_cursor():
    changed_query = executed_query().model_copy(
        update={"filters": (), "cursor": None}
    )
    with pytest.raises(DashboardInteractionDenied):
        validate(valid_receipt(query=changed_query))


def test_rows_require_unique_ids_and_exact_projected_field_order_without_extras():
    valid_row = row()
    duplicate_ids = page(rows=(valid_row, valid_row.model_copy(update={"row_id": valid_row.row_id})))
    with pytest.raises(DashboardInteractionUnavailable):
        validate(valid_receipt(page=duplicate_ids))

    extra_field_row = row(fields=(*valid_row.fields, AnalyticsFieldValue(
        field_id="field.unrequested",
        cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value="hidden"),
    )))
    with pytest.raises(DashboardInteractionUnavailable):
        validate(valid_receipt(page=page(rows=(extra_field_row,))))

    missing_field_row = row(fields=valid_row.fields[:1])
    with pytest.raises(DashboardInteractionUnavailable):
        validate(valid_receipt(page=page(rows=(missing_field_row,))))


@pytest.mark.parametrize("cursor", ["", "signed.cursor.in"])
def test_continuation_cursor_must_be_nonempty_new_and_bound_to_deterministic_order(cursor):
    with pytest.raises(DashboardInteractionUnavailable):
        validate(valid_receipt(page=page(next_cursor=cursor)))


def test_continuation_cursor_is_rejected_when_query_has_no_deterministic_order():
    ungrouped = plan(group_by=(), cursor=None)
    receipt = valid_receipt(
        query=executed_query(selected_plan=ungrouped),
        page=page(
            columns=("dashboard_value",),
            rows=(
                row(
                    fields=(
                        AnalyticsFieldValue(
                            field_id="dashboard_value",
                            cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value=12),
                        ),
                    )
                ),
            ),
            next_cursor="cursor.synthetic",
        ),
    )
    with pytest.raises(DashboardInteractionUnavailable):
        validate(receipt, selected_plan=ungrouped)


def test_page_limit_and_canonical_byte_accounting_are_rechecked():
    selected_plan = plan()
    oversized_page = page(rows=tuple(row(f"row.{index}") for index in range(11)), next_cursor=None)
    with pytest.raises(DashboardInteractionLimitExceeded):
        validate(valid_receipt(page=oversized_page), selected_plan=selected_plan)

    unchecked = page().model_copy(update={"encoded_bytes": 1})
    with pytest.raises(DashboardInteractionUnavailable):
        validate(valid_receipt(page=unchecked))


class _DashboardReader:
    async def read(self, *, scope, dashboard_id):
        return DashboardRecord(
            revision=4,
            layout=DashboardLayout(
                dashboard_id=dashboard_id,
                title_key="dashboard.synthetic",
                tiles=(
                    DashboardTile(
                        tile_id="tile.orders",
                        kpi_id="kpi.orders",
                        kpi_version=3,
                        drilldown_dimension_ids=("dimension.region",),
                        placement=DashboardPlacement(
                            column=0,
                            row=0,
                            column_span=4,
                            row_span=3,
                        ),
                    ),
                ),
            ),
        )


class _SemanticReader:
    async def authorize_kpi_execution(self, *, scope, kpi_id, version):
        assert scope == SCOPE and kpi_id == "kpi.orders" and version == 3

    async def read_kpi(self, *, scope, kpi_id, version):
        return SimpleNamespace(
            kpi_id=kpi_id,
            version=version,
            semantic_model_id="model.sales",
            semantic_model_revision=7,
        )

    async def read_model(self, *, scope, model_id):
        return SimpleNamespace(model_id=model_id, revision=7)


class _QueryAuthorizer:
    def __init__(self, *, events, should_deny=False):
        self.events = events
        self.should_deny = should_deny

    async def authorize_interaction(self, *, scope, plan, cancellation):
        self.events.append("authorize")
        if self.should_deny:
            raise AnalyticsAuthorizationDenied
        return grant()


class _QueryDispatcher:
    def __init__(self, *, events):
        self.events = events
        self.grants = []

    async def dispatch(self, *, scope, plan, grant, cancellation):
        self.events.append("dispatch")
        self.grants.append(grant)
        return DashboardQueryDispatchResult(query=executed_query(), page=page())


class _PlanPinnedService(DashboardInteractionService):
    @staticmethod
    def _build_plan(record, tile, definition, model, request):
        return plan()


def execution_request():
    return DashboardInteractionRequest(
        widget_id="tile.orders",
        kpi_id="kpi.orders",
        kpi_version=3,
        semantic_model_id="model.sales",
        semantic_model_revision=7,
        filters=(),
        drilldown=("dimension.region",),
        page_size=10,
        cursor="signed.cursor.in",
    )


def test_current_grant_is_resolved_after_semantics_and_passed_to_dispatch():
    async def scenario():
        events = []
        dispatcher = _QueryDispatcher(events=events)
        service = _PlanPinnedService(
            dashboards=_DashboardReader(),
            semantics=_SemanticReader(),
            query_authorization=_QueryAuthorizer(events=events),
            dispatcher=dispatcher,
        )

        result = await service.execute(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=execution_request(),
            cancellation=SimpleNamespace(is_set=lambda: False),
        )

        assert events == ["authorize", "dispatch"]
        assert dispatcher.grants == [grant()]
        assert result.page.dataset == DATASET

    asyncio.run(scenario())


def test_query_authorization_denial_prevents_dispatch():
    async def scenario():
        events = []
        dispatcher = _QueryDispatcher(events=events)
        service = _PlanPinnedService(
            dashboards=_DashboardReader(),
            semantics=_SemanticReader(),
            query_authorization=_QueryAuthorizer(events=events, should_deny=True),
            dispatcher=dispatcher,
        )

        with pytest.raises(DashboardInteractionDenied):
            await service.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=execution_request(),
                cancellation=SimpleNamespace(is_set=lambda: False),
            )

        assert events == ["authorize"]
        assert dispatcher.grants == []

    asyncio.run(scenario())
