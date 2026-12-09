"""Synthetic dashboard layout and persistence contract cases; NOT_RUN."""

import asyncio
from types import SimpleNamespace
from uuid import UUID

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardRecord,
    DashboardTile,
)
from dashboard_api.dashboard.postgres import (
    PostgresDashboardOperations,
    _raise_create_integrity_error,
    create_postgres_dashboard_service,
)
from dashboard_api.dashboard.service import (
    DashboardAction,
    DashboardConflict,
    DashboardDenied,
    DashboardService,
    DashboardUnavailable,
)
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=8401), subject="synthetic-author")


def layout(*, dashboard_id: str = "dashboard.sales", title_key: str = "dashboard.sales"):
    return DashboardLayout(
        dashboard_id=dashboard_id,
        title_key=title_key,
        schema_version=1,
        grid_columns=12,
        tiles=(
            DashboardTile(
                tile_id="tile.revenue",
                kpi_id="kpi.revenue",
                kpi_version=3,
                placement=DashboardPlacement(
                    column=0, row=0, column_span=6, row_span=2
                ),
            ),
            DashboardTile(
                tile_id="tile.orders",
                kpi_id="kpi.orders",
                kpi_version=2,
                placement=DashboardPlacement(
                    column=6, row=0, column_span=6, row_span=2
                ),
            ),
        ),
    )


class Authorization:
    def __init__(self, *, allowed: bool = True, fail: bool = False):
        self.allowed = allowed
        self.fail = fail
        self.calls = []

    async def is_allowed(self, *, scope, resource_type, resource_id, action):
        self.calls.append((scope, resource_type, resource_id, action))
        if self.fail:
            raise RuntimeError("synthetic policy outage")
        return self.allowed


class MemoryOperations:
    """Tenant-keyed fake implementing atomic expected-revision semantics."""

    def __init__(self):
        self.records = {}
        self.calls = []

    async def read_dashboard(self, *, scope, dashboard_id):
        self.calls.append(("read", scope, dashboard_id))
        key = (scope.tenant_id, dashboard_id)
        if key not in self.records:
            raise LookupError
        return self.records[key]

    async def create_dashboard(self, *, scope, layout):
        self.calls.append(("create", scope, layout.dashboard_id))
        key = (scope.tenant_id, layout.dashboard_id)
        if key in self.records:
            raise DashboardConflict
        record = DashboardRecord(revision=1, layout=layout)
        self.records[key] = record
        return record

    async def update_dashboard(self, *, scope, layout, expected_revision):
        self.calls.append(("update", scope, layout.dashboard_id, expected_revision))
        key = (scope.tenant_id, layout.dashboard_id)
        current = self.records.get(key)
        if current is None:
            raise LookupError
        if current.revision != expected_revision:
            raise DashboardConflict
        record = DashboardRecord(revision=current.revision + 1, layout=layout)
        self.records[key] = record
        return record


def service(*, allowed: bool = True, policy_fails: bool = False):
    authorization = Authorization(allowed=allowed, fail=policy_fails)
    operations = MemoryOperations()
    return DashboardService(authorization=authorization, operations=operations), authorization, operations


def test_versioned_layout_round_trips_stable_kpi_references_without_query_payloads():
    document = layout()

    encoded = document.model_dump(mode="json")

    assert encoded["schema_version"] == 1
    assert encoded["tiles"][0]["kpi_id"] == "kpi.revenue"
    assert encoded["tiles"][0]["kpi_version"] == 3
    assert "tenant_id" not in encoded
    assert "sql" not in encoded
    assert DashboardLayout.model_validate_json(document.model_dump_json()) == document
    assert DashboardLayout.model_validate(document.model_dump(mode="python")) == document
    with pytest.raises(ValidationError):
        DashboardLayout.model_validate(encoded)


def test_layout_rejects_unknown_schema_duplicate_tile_ids_and_out_of_grid_placements():
    valid = layout().model_dump(mode="python")
    with pytest.raises(ValidationError):
        DashboardLayout.model_validate({**valid, "schema_version": 2})

    repeated = layout().tiles[0].model_dump(mode="python")
    with pytest.raises(ValidationError):
        DashboardLayout(
            dashboard_id="dashboard.duplicate",
            title_key="dashboard.duplicate",
            tiles=(
                DashboardTile.model_validate(repeated),
                DashboardTile.model_validate({**repeated, "kpi_id": "kpi.other"}),
            ),
        )

    tile = layout().tiles[0].model_dump(mode="python")
    with pytest.raises(ValidationError):
        DashboardLayout(
            dashboard_id="dashboard.bounds",
            title_key="dashboard.bounds",
            grid_columns=12,
            tiles=(
                DashboardTile.model_validate(
                    {
                        **tile,
                        "placement": {
                            "column": 8,
                            "row": 0,
                            "column_span": 5,
                            "row_span": 2,
                        },
                    }
                ),
            ),
        )


def test_layout_rejects_overlapping_tiles_and_mutation_of_frozen_contract():
    first = layout().tiles[0]
    second = DashboardTile(
        tile_id="tile.overlap",
        kpi_id="kpi.other",
        kpi_version=1,
        placement=DashboardPlacement(column=5, row=1, column_span=3, row_span=2),
    )
    with pytest.raises(ValidationError):
        DashboardLayout(
            dashboard_id="dashboard.overlap",
            title_key="dashboard.overlap",
            tiles=(first, second),
        )
    with pytest.raises(ValidationError):
        first.kpi_version = 4


def test_layout_rejects_tile_positions_beyond_the_bounded_grid_height():
    with pytest.raises(ValidationError):
        DashboardPlacement(column=0, row=10_001, column_span=1, row_span=1)

    # The placement accepts row 10,000 in isolation, but the aggregate
    # dashboard rejects a tile that extends beyond its final row.
    edge = DashboardPlacement(column=0, row=9_999, column_span=1, row_span=1)
    tile_at_edge = layout().tiles[0].model_copy(update={"placement": edge})
    assert DashboardLayout(
        dashboard_id="dashboard.edge", title_key="dashboard.edge", tiles=(tile_at_edge,)
    ).tiles[0].placement == edge
    with pytest.raises(ValidationError, match="grid rows"):
        DashboardLayout(
            dashboard_id="dashboard.height", title_key="dashboard.height",
            tiles=(layout().tiles[0].model_copy(update={
                "placement": DashboardPlacement(
                    column=0, row=10_000, column_span=1, row_span=1
                )
            }),),
        )

    tile = layout().tiles[0].model_dump(mode="python")
    with pytest.raises(ValidationError):
        DashboardLayout(
            dashboard_id="dashboard.height",
            title_key="dashboard.height",
            tiles=(
                DashboardTile.model_validate(
                    {
                        **tile,
                        "placement": {
                            "column": 0,
                            "row": 9_999,
                            "column_span": 1,
                            "row_span": 2,
                        },
                    }
                ),
            ),
        )


def test_create_read_and_optimistic_update_increment_immutable_record_revision():
    api, authorization, operations = service()

    created = asyncio.run(
        api.save(scope=SCOPE, layout=layout(), expected_revision=None)
    )
    updated_layout = layout(title_key="dashboard.salesUpdated")
    updated = asyncio.run(
        api.save(scope=SCOPE, layout=updated_layout, expected_revision=created.revision)
    )
    loaded = asyncio.run(api.read(scope=SCOPE, dashboard_id="dashboard.sales"))

    assert created.revision == 1
    assert updated.revision == 2
    assert loaded == updated
    assert [call[-1] for call in authorization.calls] == [
        DashboardAction.DEFINE,
        DashboardAction.DEFINE,
        DashboardAction.READ,
    ]
    assert operations.calls[1][-1] == 1


def test_stale_revision_conflicts_without_overwriting_the_current_layout():
    api, _, operations = service()
    original = layout()
    asyncio.run(api.save(scope=SCOPE, layout=original, expected_revision=None))
    newer = layout(title_key="dashboard.newer")
    asyncio.run(api.save(scope=SCOPE, layout=newer, expected_revision=1))

    with pytest.raises(DashboardConflict):
        asyncio.run(
            api.save(
                scope=SCOPE,
                layout=layout(title_key="dashboard.stale"),
                expected_revision=1,
            )
        )

    assert operations.records[(SCOPE.tenant_id, "dashboard.sales")].layout == newer


def test_dashboard_ids_are_isolated_by_the_trusted_tenant_scope():
    api, _, operations = service()
    other_scope = TenantScope(tenant_id=UUID(int=8402), subject="synthetic-other")
    first_layout = layout(title_key="dashboard.firstTenant")
    second_layout = layout(title_key="dashboard.secondTenant")

    asyncio.run(api.save(scope=SCOPE, layout=first_layout, expected_revision=None))
    asyncio.run(api.save(scope=other_scope, layout=second_layout, expected_revision=None))
    first = asyncio.run(api.read(scope=SCOPE, dashboard_id="dashboard.sales"))
    second = asyncio.run(
        api.read(scope=other_scope, dashboard_id="dashboard.sales")
    )

    assert first.layout.title_key == "dashboard.firstTenant"
    assert second.layout.title_key == "dashboard.secondTenant"
    assert len(operations.records) == 2


def test_denied_read_or_save_never_calls_tenant_scoped_persistence():
    api, authorization, operations = service(allowed=False)

    with pytest.raises(DashboardDenied):
        asyncio.run(api.read(scope=SCOPE, dashboard_id="dashboard.sales"))
    with pytest.raises(DashboardDenied):
        asyncio.run(api.save(scope=SCOPE, layout=layout(), expected_revision=None))

    assert len(authorization.calls) == 2
    assert operations.calls == []


def test_policy_outage_fails_closed_before_persistence():
    api, authorization, operations = service(policy_fails=True)

    with pytest.raises(DashboardDenied):
        asyncio.run(api.save(scope=SCOPE, layout=layout(), expected_revision=None))

    assert len(authorization.calls) == 1
    assert operations.calls == []


def test_save_rejects_invalid_expected_revisions_before_policy_or_store_access():
    api, authorization, operations = service()

    for expected in (0, -1, True):
        with pytest.raises(DashboardUnavailable):
            asyncio.run(
                api.save(scope=SCOPE, layout=layout(), expected_revision=expected)
            )

    assert authorization.calls == []
    assert operations.calls == []


def test_save_revalidates_constructed_layouts_before_authorization_or_persistence():
    api, authorization, operations = service()
    valid_layout = layout()
    invalid_layout = valid_layout.model_copy(
        update={"tiles": (valid_layout.tiles[0], valid_layout.tiles[0])}
    )

    with pytest.raises(DashboardUnavailable):
        asyncio.run(
            api.save(
                scope=SCOPE,
                layout=invalid_layout,
                expected_revision=None,
            )
        )

    assert authorization.calls == []
    assert operations.calls == []


def test_postgres_composition_rejects_a_non_postgresql_metadata_url():
    with pytest.raises(ValueError):
        create_postgres_dashboard_service(
            database_url="sqlite+aiosqlite:///dashboard.db",
            authorization=Authorization(),
        )


def test_postgres_record_parser_accepts_jsonb_dict_with_list_arrays():
    document = layout()
    jsonb_row = {
        "revision": 4,
        "schema_version": 1,
        "layout": document.model_dump(mode="json"),
    }

    restored = PostgresDashboardOperations._record(jsonb_row)

    assert isinstance(jsonb_row["layout"]["tiles"], list)
    assert restored.revision == 4
    assert restored.layout == document
    assert isinstance(restored.layout.tiles, tuple)


@pytest.mark.parametrize(
    ("sqlstate", "constraint_name", "expected_exception"),
    [
        ("23505", "pk_dashboard_heads", DashboardConflict),
        ("23505", "dashboard_layout_revisions_pkey", DashboardUnavailable),
        ("23503", "dashboard_heads_tenant_id_fkey", DashboardUnavailable),
        ("23514", "dashboard_layout_revisions_check", DashboardUnavailable),
    ],
)
def test_create_integrity_error_mapping_only_reports_head_duplicate(
    sqlstate, constraint_name, expected_exception
):
    driver_error = RuntimeError("synthetic database constraint result")
    driver_error.sqlstate = sqlstate
    driver_error.diag = SimpleNamespace(constraint_name=constraint_name)
    error = IntegrityError("synthetic insert", {}, driver_error)

    with pytest.raises(expected_exception):
        _raise_create_integrity_error(error)
