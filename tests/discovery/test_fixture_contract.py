"""Structural contract for deterministic synthetic discovery fixtures only.

These assertions validate fixture shape and safe contents; they do not exercise
application behavior or establish connector, authorization, or performance results.
"""

import json
from pathlib import Path


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "manifest.json"


def _fixture() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def test_fixture_declares_explicit_synthetic_schema_objects() -> None:
    fixture = _fixture()
    schema = fixture["synthetic_schema"]
    object_ids = {obj["id"] for obj in fixture["objects"]}

    assert fixture["synthetic_only"] is True
    assert schema["supported"] is True
    assert schema["engine_label"] == "synthetic-relational-v1"
    assert set(schema["objects"]) == object_ids
    assert schema["absent_object_id"] not in object_ids
    assert schema["unsupported_object_id"] not in object_ids
    assert schema["unsupported_kind"]


def test_fixture_grants_are_tenant_specific_and_deny_by_default() -> None:
    fixture = _fixture()
    actors = {actor["id"]: actor for actor in fixture["actors"]}

    assert fixture["row_policy"] == {
        "tenant_scope_required": True,
        "ungranted_rows": "DENY",
    }
    assert fixture["expected_security"]["ungranted_metadata"] == "DENY"
    assert fixture["expected_security"]["cross_tenant_discovery"] == "DENY"
    assert fixture["expected_security"]["cross_tenant_mapping_read"] == "DENY"
    for grant in fixture["metadata_grants"]:
        assert grant["actor_id"] in actors
        assert actors[grant["actor_id"]]["tenant_id"] == grant["tenant_id"]
        assert grant["object_id"] in fixture["synthetic_schema"]["objects"]
        assert grant["privileges"]

    assert fixture["expected_security"]["reader_approval"] == "DENY"
    assert fixture["expected_security"]["anonymous_access"] == "DENY"


def test_fixture_distinguishes_missing_null_zero_and_schema_states() -> None:
    fixture = _fixture()
    values = fixture["edge_values"]

    assert values["zero"] == 0
    assert values["null"] is None
    assert values["missing"] == "ABSENT"
    assert values["unavailable"] == "SOURCE_UNAVAILABLE"
    assert len({"zero", "null", values["missing"], values["unavailable"]}) == 4
    assert fixture["expected_security"]["missing_vs_zero"] == "DISTINCT"
    assert fixture["expected_security"]["unsupported_vs_absent"] == "DISTINCT"
    assert fixture["synthetic_schema"]["absent_object_id"] != fixture["synthetic_schema"]["unsupported_object_id"]
    assert fixture["expected_security"]["auto_approval"] == "DENY"
    assert fixture["mapping"]["status"] == "proposed"
    assert fixture["mapping"]["approved_by"] is None


def test_resource_boundaries_are_explicit_and_payload_cap_is_inclusive() -> None:
    bounds = _fixture()["resource_boundaries"]

    assert bounds["deadline_seconds"] == 10
    assert bounds["max_rows"] == 10_000
    assert bounds["max_page_rows"] == 1_000
    assert bounds["max_payload_bytes_inclusive"] == 10 * 1024 * 1024
    assert bounds["payload_bytes_at_cap"] == bounds["max_payload_bytes_inclusive"]
    assert bounds["payload_bytes_over_cap"] == bounds["max_payload_bytes_inclusive"] + 1
    assert bounds["over_limit_rows"] == bounds["max_rows"] + 1
    assert bounds["over_limit_page_rows"] == bounds["max_page_rows"] + 1


def test_fixture_contains_no_customer_data_or_connection_secrets() -> None:
    fixture = _fixture()
    assert fixture["synthetic_only"] is True
    assert fixture["source_writes"] is False

    forbidden_key_parts = ("password", "secret", "credential", "connection_string", "dsn", "host", "customer")
    forbidden_value_markers = ("customer", "password=", "secret=", "://", "bearer ", "api_key")

    def walk(value: object) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                normalized_key = key.lower()
                assert not any(part in normalized_key for part in forbidden_key_parts)
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
        elif isinstance(value, str):
            normalized_value = value.lower()
            assert not any(marker in normalized_value for marker in forbidden_value_markers)

    walk(fixture)
