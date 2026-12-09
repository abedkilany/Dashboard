"""Source route contracts; authored for D-W08-R20-001, execution NOT_RUN."""

from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from dashboard_api.analytics.contracts import AnalyticsDataset
from dashboard_api.analytics.sync import SyncFreshness, SyncOutcome
from dashboard_api.api.sources import MappingDecisionResponse, RegisteredSourceResponse, router
from dashboard_api.discovery.catalog import CatalogPage, DiscoveryState
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_ID = uuid4()
SCOPE = TenantScope(tenant_id=TENANT_ID, subject="pilot-operator")


class SourceService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, TenantScope, dict[str, object]]] = []

    async def discover(self, *, scope, source_id, request, page_token):
        self.calls.append(("discover", scope, {"source_id": source_id, "page_token": page_token}))
        return CatalogPage(
            tenant_id=scope.tenant_id,
            source_id=source_id,
            source_revision=2,
            items=(),
            next_page_token=None,
            state=DiscoveryState.EMPTY,
        )

    async def register_source(self, *, scope, source_id, display_name, engine, secret_ref, read_only):
        self.calls.append(("register", scope, {"source_id": source_id, "display_name": display_name, "engine": engine, "secret_ref": secret_ref, "read_only": read_only}))
        return RegisteredSourceResponse(
            source_id=source_id,
            display_name=display_name,
            engine="postgresql",
            revision=1,
            read_only=True,
        )

    async def decide_mapping(self, *, scope, mapping_id, expected_revision, expected_token, approve):
        self.calls.append(("mapping", scope, {"mapping_id": mapping_id, "expected_revision": expected_revision, "expected_token": expected_token, "approve": approve}))
        return MappingDecisionResponse(
            mapping_id=mapping_id,
            revision=1,
            state="approved",
            expected_token="decision-v1",
        )

    async def create_mapping(self, *, scope, source_id, source_revision, object_id, field_id, schema_fingerprint, target_id, request_id):
        self.calls.append(("create_mapping", scope, {"source_id": source_id, "source_revision": source_revision, "object_id": object_id, "field_id": field_id, "target_id": target_id}))
        return MappingDecisionResponse(
            mapping_id="mapping-1",
            revision=1,
            state="draft",
            expected_token="mapping-token-1",
        )

    async def sync_dataset(self, *, scope, source_id, dataset_id):
        self.calls.append(("sync", scope, {"source_id": source_id, "dataset_id": dataset_id}))
        return SyncOutcome(
            dataset=AnalyticsDataset(
                dataset_id=dataset_id,
                source_id=source_id,
                source_revision=2,
                dataset_revision=1,
            ),
            freshness=SyncFreshness.UNAVAILABLE,
            checkpoint=None,
            applied_changes=0,
            issue="source_unavailable",
        )

    async def sync_status(self, *, scope, sync_id):
        self.calls.append(("status", scope, {"sync_id": sync_id}))
        return await self.sync_dataset(scope=scope, source_id="synthetic-source", dataset_id=sync_id)


def make_client(*, scope: TenantScope | None = SCOPE, service: object | None = None) -> tuple[TestClient, SourceService | None]:
    app = FastAPI()
    app.include_router(router)
    selected_service = service if service is not None else SourceService()
    if selected_service is not None:
        app.state.source_api_service = selected_service

    @app.middleware("http")
    async def install_trusted_scope(request: Request, call_next):
        request.state.tenant_scope = scope
        return await call_next(request)

    return TestClient(app), selected_service if isinstance(selected_service, SourceService) else None


def test_discovery_forwards_only_server_scope_and_opaque_handles() -> None:
    client, service = make_client()

    response = client.post(
        "/api/v1/sources/orders-source/discover?page_token=c1.next",
        json={"schema_name": "public", "object_name": "orders"},
    )

    assert response.status_code == 200
    assert response.json()["source_revision"] == 2
    assert service is not None
    assert service.calls == [("discover", SCOPE, {"source_id": "orders-source", "page_token": "c1.next"})]


def test_source_registration_binds_reference_and_does_not_echo_it() -> None:
    client, service = make_client()

    response = client.post(
        "/api/v1/sources",
        json={
            "source_id": "orders-source",
            "display_name": "Synthetic orders",
            "engine": "postgresql",
            "secret_ref": "secret://pilot/orders-source/rev-1",
            "read_only": True,
        },
    )

    assert response.status_code == 201
    assert response.json() == {
        "source_id": "orders-source",
        "display_name": "Synthetic orders",
        "engine": "postgresql",
        "revision": 1,
        "read_only": True,
    }
    assert "secret_ref" not in response.json()
    assert service is not None
    assert service.calls[0][0:2] == ("register", SCOPE)


def test_source_registration_rejects_secret_material_and_tenant_selector() -> None:
    client, service = make_client()

    response = client.post(
        "/api/v1/sources",
        json={
            "source_id": "orders-source",
            "display_name": "Synthetic orders",
            "engine": "postgresql",
            "secret_ref": "secret://pilot/orders-source/rev-1",
            "read_only": True,
            "password": "not-allowed",
            "tenant_id": str(TENANT_ID),
        },
    )

    assert response.status_code == 422
    assert service is not None
    assert service.calls == []


def test_source_registration_rejects_path_traversal_reference() -> None:
    client, service = make_client()

    response = client.post(
        "/api/v1/sources",
        json={
            "source_id": "orders-source",
            "display_name": "Synthetic orders",
            "engine": "postgresql",
            "secret_ref": "secret://pilot/../outside",
            "read_only": True,
        },
    )

    assert response.status_code == 422
    assert service is not None
    assert service.calls == []


def test_discovery_rejects_client_credentials_and_tenant_fields() -> None:
    client, service = make_client()

    response = client.post(
        "/api/v1/sources/orders-source/discover",
        json={"schema_name": "public", "password": "must-not-be-accepted", "tenant_id": str(TENANT_ID)},
    )

    assert response.status_code == 422
    assert service is not None
    assert service.calls == []


def test_untrusted_or_missing_scope_fails_closed() -> None:
    client, service = make_client(scope=None)

    response = client.post("/api/v1/sources/orders-source/discover", json={})

    assert response.status_code == 401
    assert service is not None
    assert service.calls == []


def test_mapping_approval_uses_expected_revision_token() -> None:
    client, service = make_client()

    response = client.put(
        "/api/v1/mappings/map-1/decision",
        json={"approved": True, "expected_revision": 1, "expected_token": "decision-before"},
    )

    assert response.status_code == 200
    assert response.json()["state"] == "approved"
    assert service is not None
    assert service.calls == [("mapping", SCOPE, {"mapping_id": "map-1", "expected_revision": 1, "expected_token": "decision-before", "approve": True})]


def test_mapping_draft_uses_scoped_catalog_and_target_handles() -> None:
    client, service = make_client()

    response = client.post(
        "/api/v1/mappings",
        json={
            "source_id": "orders-source",
            "source_revision": 2,
            "object_id": "catalog-object-1",
            "field_id": "catalog-field-1",
            "schema_fingerprint": "fingerprint-1",
            "target_id": "semantic.amount",
            "request_id": "mapping-create-1",
        },
    )

    assert response.status_code == 201
    assert response.json() == {
        "mapping_id": "mapping-1",
        "revision": 1,
        "state": "draft",
        "expected_token": "mapping-token-1",
    }
    assert service is not None
    assert service.calls[0][0:2] == ("create_mapping", SCOPE)


def test_missing_source_runtime_is_unavailable() -> None:
    client, _ = make_client(service=None)
    client.app.state.source_api_service = None

    response = client.post("/api/v1/sources/orders-source/discover", json={})

    assert response.status_code == 503
