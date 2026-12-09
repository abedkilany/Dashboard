"""Focused runtime composition contracts. These tests are authored, not run."""

from fastapi.testclient import TestClient

from dashboard_api.config import Settings
from dashboard_api.main import create_app
from dashboard_api.runtime import _control, _DatasetResolver


def test_unconfigured_runtime_is_not_ready_and_routes_are_present() -> None:
    app = create_app(Settings(environment="test"))
    with TestClient(app) as client:
        response = client.get("/api/v1/ready")
        assert response.status_code == 503
    route_paths = {route.path for route in app.routes}
    assert "/api/v1/sources" in route_paths
    assert "/api/v1/sources/{source_id}/discover" in route_paths
    assert "/api/v1/dashboards/{dashboard_id}/exports" in route_paths
    assert "/api/v1/semantic/models/{model_id}" in route_paths


def test_runtime_refuses_missing_database_urls_without_defaults() -> None:
    from dashboard_api.runtime import create_runtime

    try:
        create_runtime(Settings(environment="production"))
    except RuntimeError as error:
        assert "database URLs are required" in str(error)
    else:
        raise AssertionError("runtime must require both configured database URLs")


def test_runtime_limits_are_explicit_and_bounded() -> None:
    control = _control(page_size=25)
    assert control.limits.max_page_size == 25
    assert control.limits.max_rows >= control.limits.max_page_size
    assert control.limits.max_bytes > 0


def test_dataset_resolver_cannot_select_ambiguous_objects() -> None:
    class Source:
        identity = type("Identity", (), {"source_id": "synthetic-postgres", "engine": "postgresql"})()
        revision = 1

    class Sources:
        async def get(self, **_kwargs):
            return Source()

    class Mappings:
        async def approved_for_source(self, **_kwargs):
            return (
                type("Map", (), {"object_id": "cat_a", "target_id": "sales.total", "revision": 1,
                                  "mapping_id": "map_a", "field_id": "amount", "schema_fingerprint": "fp"})(),
                type("Map", (), {"object_id": "cat_b", "target_id": "sales.total", "revision": 1,
                                  "mapping_id": "map_b", "field_id": "amount", "schema_fingerprint": "fp"})(),
            )

    class Mapped:
        async def resolve_approved_dataset(self, *, scope, dataset):
            del scope
            return type("Binding", (), {
                "schema_name": "public", "table_name": "orders",
                "source_columns_by_field": (("sales.total", "amount"),),
                "dataset": dataset,
            })()

    resolver = _DatasetResolver(sources=Sources(), mappings=Mappings(), mapped=Mapped())
    import asyncio
    from uuid import uuid4
    from dashboard_api.security.tenant_authorization import TenantScope

    result = asyncio.run(resolver.resolve_for_fields(
        scope=TenantScope(tenant_id=uuid4(), subject="subject-a"),
        required_fields=frozenset({"sales.total"}),
    ))
    assert result is None
