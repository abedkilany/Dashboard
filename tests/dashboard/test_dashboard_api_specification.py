"""Synthetic dashboard HTTP boundary specifications; authored, NOT_RUN."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi.testclient import TestClient
from pydantic import BaseModel

from dashboard_api.analytics.semantic_result import SemanticProvenance
from dashboard_api.api.dashboard import DashboardServices
from dashboard_api.config import Settings
from dashboard_api.main import create_app
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=801), subject="synthetic-dashboard-user")


class _View(BaseModel):
    widget_id: str = "tile.synthetic"
    kpi_id: str = "kpi.synthetic"
    kpi_version: int = 2


class _Bound:
    scope = SCOPE
    dashboard_id = "dashboard.synthetic"
    dashboard_revision = 8
    widget_id = "tile.synthetic"
    kpi_id = "kpi.synthetic"
    kpi_version = 2
    semantic_model_id = "model.synthetic"
    semantic_model_revision = 5
    view = _View()
    provenance_by_field = (("dashboard_value", SemanticProvenance(
        model_id="model.synthetic",
        model_revision=5,
        dataset_id="dataset.synthetic",
        dataset_revision=3,
        source_id="source.synthetic",
        source_revision=4,
        field_id="measure.synthetic",
        lineage_ids=("lineage.synthetic",),
        freshness_checked_at=datetime(2026, 12, 6, tzinfo=timezone.utc),
    )),)

    def provenance_for_field(self, field_id):
        return next((value for key, value in self.provenance_by_field if key == field_id), None)


class _Visualizations:
    def __init__(self):
        self.received = None

    async def render(self, **kwargs):
        self.received = kwargs
        return _Bound()


def _client(*, with_scope: bool, services=None):
    app = create_app(Settings(environment="test"), dashboard_services=services)
    if with_scope:
        @app.middleware("http")
        async def trusted_test_scope(request, call_next):
            request.state.tenant_scope = SCOPE
            return await call_next(request)
    return TestClient(app, raise_server_exceptions=False)


def test_dashboard_routes_require_trusted_tenant_scope():
    response = _client(with_scope=False).get("/api/v1/dashboards/dashboard.synthetic")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_dashboard_routes_fail_closed_when_production_ports_are_absent():
    response = _client(with_scope=True).get("/api/v1/dashboards/dashboard.synthetic")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "detail" not in response.json()


def test_visualization_http_response_binds_exact_revision_and_lineage():
    visualizations = _Visualizations()
    services = DashboardServices(
        dashboards=object(), interactions=object(), visualizations=visualizations,
        exports=object(),
    )
    response = _client(with_scope=True, services=services).post(
        "/api/v1/dashboards/dashboard.synthetic/visualizations?expected_revision=8",
        json={"widget_id": "tile.synthetic"},
    )

    assert response.status_code == 200
    body = response.json()
    assert visualizations.received["expected_dashboard_revision"] == 8
    assert body["dashboard_revision"] == 8
    assert body["widget_id"] == "tile.synthetic"
    assert body["kpi_id"] == "kpi.synthetic" and body["kpi_version"] == 2
    assert body["semantic_model_id"] == "model.synthetic"
    assert body["semantic_model_revision"] == 5
    assert body["provenance"][0]["lineage_ids"] == ["lineage.synthetic"]
    assert body["provenance"][0]["source_revision"] == 4


def test_interaction_requires_revision_and_maps_stale_binding_safely():
    from dashboard_api.dashboard.interactions import DashboardInteractionConflict

    class _Interactions:
        received = None

        async def execute(self, **kwargs):
            self.received = kwargs
            raise DashboardInteractionConflict

    interactions = _Interactions()
    services = DashboardServices(
        dashboards=object(), interactions=interactions, visualizations=object(),
        exports=object(),
    )
    response = _client(with_scope=True, services=services).post(
        "/api/v1/dashboards/dashboard.synthetic/interactions",
        json={
            "expected_revision": 8,
            "request": {
                "widget_id": "tile.synthetic",
                "kpi_id": "kpi.synthetic",
                "kpi_version": 2,
                "semantic_model_id": "model.synthetic",
                "semantic_model_revision": 5,
                "filters": [],
                "drilldown": [],
                "page_size": 10,
                "cursor": None,
            },
        },
    )

    assert interactions.received["expected_dashboard_revision"] == 8
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VERSION_CONFLICT"
    assert "detail" not in response.json()


def test_provider_failure_returns_safe_retryable_service_error():
    class _BrokenVisualizations:
        async def render(self, **kwargs):
            raise RuntimeError("private provider diagnostic")

    services = DashboardServices(
        dashboards=object(), interactions=object(),
        visualizations=_BrokenVisualizations(), exports=object(),
    )
    response = _client(with_scope=True, services=services).post(
        "/api/v1/dashboards/dashboard.synthetic/visualizations?expected_revision=8",
        json={"widget_id": "tile.synthetic"},
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert response.json()["error"]["retryable"] is True
    assert "private provider diagnostic" not in response.text
    assert "detail" not in response.json()


def test_export_requires_and_forwards_exact_dashboard_revision():
    from dashboard_api.dashboard.exports import DashboardExportConflict

    class _Exports:
        received = None

        async def export_table(self, **kwargs):
            self.received = kwargs
            raise DashboardExportConflict

    exports = _Exports()
    services = DashboardServices(
        dashboards=object(), interactions=object(), visualizations=object(),
        exports=exports,
    )
    response = _client(with_scope=True, services=services).post(
        "/api/v1/dashboards/dashboard.synthetic/exports?format=json",
        json={
            "expected_revision": 8,
            "request": {"widget_id": "tile.synthetic"},
        },
    )

    assert exports.received["expected_dashboard_revision"] == 8
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VERSION_CONFLICT"
    assert "detail" not in response.json()


def test_visualization_requires_expected_revision():
    services = DashboardServices(
        dashboards=object(), interactions=object(), visualizations=object(),
        exports=object(),
    )
    response = _client(with_scope=True, services=services).post(
        "/api/v1/dashboards/dashboard.synthetic/visualizations",
        json={"widget_id": "tile.synthetic"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"
    assert "detail" not in response.json()


def test_visualization_limit_and_cancellation_have_stable_public_outcomes():
    from dashboard_api.dashboard.visualization import (
        VisualizationCancelled,
        VisualizationLimitExceeded,
    )

    class _LimitedVisualizations:
        async def render(self, **kwargs):
            raise VisualizationLimitExceeded

    services = DashboardServices(
        dashboards=object(), interactions=object(),
        visualizations=_LimitedVisualizations(), exports=object(),
    )
    response = _client(with_scope=True, services=services).post(
        "/api/v1/dashboards/dashboard.synthetic/visualizations?expected_revision=8",
        json={"widget_id": "tile.synthetic"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"

    class _CancelledVisualizations:
        async def render(self, **kwargs):
            raise VisualizationCancelled

    cancelled_services = DashboardServices(
        dashboards=object(), interactions=object(),
        visualizations=_CancelledVisualizations(), exports=object(),
    )
    cancelled = _client(with_scope=True, services=cancelled_services).post(
        "/api/v1/dashboards/dashboard.synthetic/visualizations?expected_revision=8",
        json={"widget_id": "tile.synthetic"},
    )
    assert cancelled.status_code == 409
    assert cancelled.json()["error"]["code"] == "VERSION_CONFLICT"
    assert "detail" not in cancelled.json()
