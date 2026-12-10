"""HTTP JSON decoding regressions for the semantic and dashboard APIs.

Specifications are authored only. Do not execute this file without the
owner's scoped authorization for the exact revision.
"""

from decimal import Decimal
from datetime import date, datetime, timezone
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from dashboard_api.analytics.contracts import FilterOperator
from dashboard_api.analytics.semantic import (
    SemanticModel,
    SemanticScalarType,
)
from dashboard_api.analytics.semantic_api import SemanticAction, SemanticApiService
from dashboard_api.api.dashboard import DashboardServices
from dashboard_api.config import Settings
from dashboard_api.dashboard.interactions import DashboardInteractionConflict
from dashboard_api.dashboard.layout import DashboardRecord
from dashboard_api.dashboard.exports import DashboardExportConflict
from dashboard_api.dashboard.visualization import ChartStyle, VisualizationUnavailable
from dashboard_api.main import create_app
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=991), subject="json-contract-user")
DECIMAL_TOKEN = "12345678901234567890.1234567890123456789"


class _DashboardOperations:
    def __init__(self):
        self.received = None

    async def save(self, *, scope, layout, expected_revision):
        self.received = (scope, layout, expected_revision)
        return DashboardRecord(revision=1, layout=layout)


class _Interactions:
    def __init__(self):
        self.received = None

    async def execute(self, **kwargs):
        self.received = kwargs
        raise DashboardInteractionConflict


class _Visualizations:
    def __init__(self):
        self.received = None

    async def render(self, **kwargs):
        self.received = kwargs
        raise VisualizationUnavailable


class _Exports:
    def __init__(self):
        self.received = None

    async def export_table(self, **kwargs):
        self.received = kwargs
        raise DashboardExportConflict


def _dashboard_services(*, dashboards=None, interactions=None, visualizations=None, exports=None):
    return DashboardServices(
        dashboards=dashboards or object(),
        interactions=interactions or object(),
        visualizations=visualizations or object(),
        exports=exports or object(),
    )


def _client(*, services=None, semantic_service=None):
    app = create_app(Settings(environment="test"), dashboard_services=services)
    if semantic_service is not None:
        app.state.semantic_api_service = semantic_service

    @app.middleware("http")
    async def trusted_scope(request, call_next):
        request.state.tenant_scope = SCOPE
        return await call_next(request)

    return TestClient(app, raise_server_exceptions=False)


def _post_raw(client, path, body, *, media_type="application/json"):
    return client.post(
        path,
        content=body,
        headers={"content-type": media_type},
    )


def _decimal_filter():
    return (
        '{"dimension_id":"dimension.amount","value_type":"decimal",'
        f'"operator":"eq","value":{DECIMAL_TOKEN}'
        "}"
    )


def _date_filter(dimension_id, value_type, value):
    return (
        '{"dimension_id":"' + dimension_id + '","value_type":"'
        + value_type + '","operator":"eq","value":"' + value + '"}'
    )


def _assert_safe_422(response):
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"
    assert "detail" not in response.json()


def test_save_route_decodes_nested_json_arrays_and_preserves_openapi_schema():
    dashboards = _DashboardOperations()
    client = _client(services=_dashboard_services(dashboards=dashboards))
    body = (
        '{"layout":{"schema_version":1,"dashboard_id":"dashboard.json",'
        '"title_key":"dashboard.title","grid_columns":12,"tiles":['
        '{"tile_id":"tile.json","kpi_id":"kpi.json","kpi_version":2,'
        '"visualization_key":"table","placement":{"column":0,"row":0,'
        '"column_span":6,"row_span":2}}]},"expected_revision":null}'
    )

    response = client.put(
        "/api/v1/dashboards/dashboard.json",
        content=body,
        headers={"content-type": "application/vnd.dashboard+json; charset=utf-8"},
    )

    assert response.status_code == 200
    _, layout, expected_revision = dashboards.received
    assert expected_revision is None
    assert isinstance(layout.tiles, tuple)
    assert layout.tiles[0].visualization_key == "table"
    assert response.json()["layout"]["tiles"][0]["tile_id"] == "tile.json"
    spec = client.get("/openapi.json").json()["paths"]["/api/v1/dashboards/{dashboard_id}"]["put"]
    assert spec["requestBody"]["content"]["application/json"]["schema"]["type"] == "object"


def test_interaction_route_decodes_filter_array_enum_and_exact_decimal():
    interactions = _Interactions()
    client = _client(services=_dashboard_services(interactions=interactions))
    body = (
        '{"expected_revision":8,"request":{"widget_id":"tile.json",'
        '"kpi_id":"kpi.json","kpi_version":2,"semantic_model_id":"model.json",'
        '"semantic_model_revision":4,"filters":[' + _decimal_filter() + ','
        + _date_filter("dimension.day", "date", "2026-12-06") + ','
        + _date_filter("dimension.created", "datetime", "2026-12-06T09:08:07Z") +
        ',{"dimension_id":"dimension.enabled","value_type":"boolean",'
        '"operator":"eq","value":true}'
        ',{"dimension_id":"dimension.count","value_type":"integer",'
        '"operator":"eq","value":17}'
        ',{"dimension_id":"dimension.code","value_type":"text",'
        '"operator":"eq","value":"north"}'
        '],"drilldown":[],"page_size":20,"cursor":null}}'
    )

    response = _post_raw(
        client, "/api/v1/dashboards/dashboard.json/interactions", body
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VERSION_CONFLICT"
    parsed = interactions.received["request"]
    assert isinstance(parsed.filters, tuple)
    assert parsed.filters[0].operator is FilterOperator.EQ
    assert parsed.filters[0].value == Decimal(DECIMAL_TOKEN)
    assert str(parsed.filters[0].value) == DECIMAL_TOKEN
    assert parsed.filters[1].value == date(2026, 12, 6)
    assert type(parsed.filters[1].value) is date
    assert parsed.filters[2].value == datetime(2026, 12, 6, 9, 8, 7, tzinfo=timezone.utc)
    assert type(parsed.filters[2].value) is datetime
    assert parsed.filters[3].value is True
    assert type(parsed.filters[4].value) is int and parsed.filters[4].value == 17
    assert parsed.filters[5].value == "north"
    spec = client.get("/openapi.json").json()["paths"]["/api/v1/dashboards/{dashboard_id}/interactions"]["post"]
    assert spec["requestBody"]["content"]["application/json"]["schema"]["type"] == "object"


def test_visualization_route_decodes_filter_array_enum_and_exact_decimal():
    visualizations = _Visualizations()
    client = _client(services=_dashboard_services(visualizations=visualizations))
    body = (
        '{"widget_id":"tile.json","filters":[' + _decimal_filter() +
        '],"drilldown":[],"page_size":32,"cursor":null,'
        '"chart_style":"line"}'
    )

    response = _post_raw(
        client,
        "/api/v1/dashboards/dashboard.json/visualizations?expected_revision=8",
        body,
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    parsed = visualizations.received["request"]
    assert isinstance(parsed.filters, tuple)
    assert parsed.filters[0].operator is FilterOperator.EQ
    assert str(parsed.filters[0].value) == DECIMAL_TOKEN
    assert parsed.chart_style is ChartStyle.LINE
    spec = client.get("/openapi.json").json()["paths"]["/api/v1/dashboards/{dashboard_id}/visualizations"]["post"]
    assert spec["requestBody"]["content"]["application/json"]["schema"]["type"] == "object"
    assert any(
        item["name"] == "expected_revision" for item in spec["parameters"]
    )


def test_export_route_decodes_filter_array_enum_and_exact_decimal():
    exports = _Exports()
    client = _client(services=_dashboard_services(exports=exports))
    body = (
        '{"expected_revision":8,"request":{"widget_id":"tile.json",'
        '"filters":[' + _decimal_filter() +
        '],"drilldown":[],"page_size":12,"cursor":null}}'
    )

    response = _post_raw(
        client, "/api/v1/dashboards/dashboard.json/exports?format=csv", body
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VERSION_CONFLICT"
    parsed = exports.received["request"]
    assert isinstance(parsed.filters, tuple)
    assert parsed.filters[0].operator is FilterOperator.EQ
    assert str(parsed.filters[0].value) == DECIMAL_TOKEN
    assert exports.received["format"].value == "csv"
    spec = client.get("/openapi.json").json()["paths"]["/api/v1/dashboards/{dashboard_id}/exports"]["post"]
    assert spec["requestBody"]["content"]["application/json"]["schema"]["type"] == "object"


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        (
            "put",
            "/api/v1/dashboards/dashboard.json",
            '{"layout":{"schema_version":1,"dashboard_id":"dashboard.json",'
            '"dashboard_id":"dashboard.other","title_key":"dashboard.title",'
            '"tiles":[]},"expected_revision":null}',
        ),
        (
            "post",
            "/api/v1/dashboards/dashboard.json/interactions",
            '{"expected_revision":8,"expected_revision":9,"request":{}}',
        ),
        (
            "post",
            "/api/v1/dashboards/dashboard.json/visualizations?expected_revision=8",
            '{"widget_id":"tile.json","widget_id":"tile.other"}',
        ),
        (
            "post",
            "/api/v1/dashboards/dashboard.json/exports",
            '{"expected_revision":8,"request":{"widget_id":"tile.json",'
            '"widget_id":"tile.other"}}',
        ),
    ],
)
def test_all_dashboard_write_routes_reject_duplicate_keys_safely(method, path, body):
    client = _client(services=_dashboard_services())

    response = (
        client.put(path, content=body, headers={"content-type": "application/json"})
        if method == "put"
        else _post_raw(client, path, body)
    )

    _assert_safe_422(response)


def test_layout_domain_validation_returns_safe_422_before_persistence():
    dashboards = _DashboardOperations()
    client = _client(services=_dashboard_services(dashboards=dashboards))
    body = (
        '{"layout":{"schema_version":1,"dashboard_id":"dashboard.json",'
        '"title_key":"dashboard.title","grid_columns":12,"tiles":['
        '{"tile_id":"tile.one","kpi_id":"kpi.one","kpi_version":1,'
        '"placement":{"column":0,"row":0,"column_span":6,"row_span":2}},'
        '{"tile_id":"tile.two","kpi_id":"kpi.two","kpi_version":1,'
        '"placement":{"column":2,"row":1,"column_span":6,"row_span":2}}]},'
        '"expected_revision":null}'
    )

    response = client.put(
        "/api/v1/dashboards/dashboard.json",
        content=body,
        headers={"content-type": "application/json"},
    )

    _assert_safe_422(response)
    assert dashboards.received is None


def test_non_json_constants_and_invalid_enum_return_stable_safe_422():
    client = _client(services=_dashboard_services())
    non_json = (
        '{"widget_id":"tile.json","filters":[{"dimension_id":"dimension.amount",'
        '"value_type":"decimal","operator":"eq","value":NaN}]}'
    )
    invalid_enum = (
        '{"widget_id":"tile.json","filters":[{"dimension_id":"dimension.amount",'
        '"value_type":"decimal","operator":"exec","value":1.25}]}'
    )

    _assert_safe_422(_post_raw(
        client,
        "/api/v1/dashboards/dashboard.json/visualizations?expected_revision=8",
        non_json,
    ))
    _assert_safe_422(_post_raw(
        client,
        "/api/v1/dashboards/dashboard.json/visualizations?expected_revision=8",
        invalid_enum,
    ))


class _SemanticAuthorization:
    async def is_allowed(self, *, scope, resource_type, resource_id, action):
        return action is SemanticAction.DEFINE


class _SemanticOperations:
    def __init__(self):
        self.received = None

    async def define_model(self, *, scope, model):
        self.received = model
        return model


def test_existing_semantic_put_keeps_json_mode_array_and_enum_compatibility():
    operations = _SemanticOperations()
    service = SemanticApiService(
        authorization=_SemanticAuthorization(),
        operations=operations,
    )
    client = _client(semantic_service=service)
    body = (
        '{"model_id":"model.json","revision":1,"label_key":"model.label",'
        '"entities":[{"entity_id":"entity.orders","label_key":"entity.orders",'
        '"dimensions":[{"dimension_id":"dimension.amount",'
        '"label_key":"dimension.amount","field_id":"field.amount",'
        '"data_type":{"kind":"decimal","precision":24,"scale":4}}],'
        '"measures":[]}],"relationships":[]}'
    )

    response = client.put(
        "/api/v1/semantic/models/model.json",
        content=body,
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 200
    model = operations.received
    assert isinstance(model, SemanticModel)
    assert isinstance(model.entities, tuple)
    assert isinstance(model.entities[0].dimensions, tuple)
    assert model.entities[0].dimensions[0].data_type.kind is SemanticScalarType.DECIMAL
    spec = client.get("/openapi.json").json()["paths"]["/api/v1/semantic/models/{model_id}"]["put"]
    assert spec["requestBody"]["content"]["application/json"]["schema"]["type"] == "object"


@pytest.mark.parametrize("token", ["1e0", "1.0", "1E+0"])
def test_fractional_or_exponent_tokens_do_not_become_strict_integer_fields(token):
    dashboards = _DashboardOperations()
    interactions = _Interactions()
    visualizations = _Visualizations()
    client = _client(services=_dashboard_services(
        dashboards=dashboards, interactions=interactions, visualizations=visualizations,
    ))
    layout = '{"schema_version":1,"dashboard_id":"dashboard.json","title_key":"dashboard.title","tiles":[]}'
    for body in (
        '{"layout":' + layout + ',"expected_revision":' + token + '}',
        '{"layout":' + layout.replace('"schema_version":1', '"schema_version":' + token) + '}',
    ):
        _assert_safe_422(client.put("/api/v1/dashboards/dashboard.json", content=body,
                                   headers={"content-type": "application/json"}))
    _assert_safe_422(_post_raw(client, "/api/v1/dashboards/dashboard.json/visualizations?expected_revision=8",
                              '{"widget_id":"tile.json","page_size":' + token + '}'))
    assert dashboards.received is None and visualizations.received is None

    operations = _SemanticOperations()
    semantic = SemanticApiService(authorization=_SemanticAuthorization(), operations=operations)
    body = '{"model_id":"model.json","revision":' + token + ',"label_key":"model.label","entities":[],"relationships":[]}'
    _assert_safe_422(_client(semantic_service=semantic).put(
        "/api/v1/semantic/models/model.json", content=body,
        headers={"content-type": "application/json"}))
    assert operations.received is None
