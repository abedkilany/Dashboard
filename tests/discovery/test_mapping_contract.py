"""Versioned behavioral test vectors for mapping contract v1.

Design-only: the implementation is hard-gated on P03-T01-L01 and
P01-T05-L01. These named cases are not runnable against production code yet;
they specify outcomes for the eventual adapter/API tests and use synthetic data.
Do not interpret these vectors as evidence of implemented behavior.
"""

from dataclasses import dataclass

import pytest


@dataclass(frozen=True)
class MappingCase:
    case_id: str
    setup: str
    action: str
    expected: str
    security_boundary: str


# Synthetic tenant/source/field/target identifiers only. The implementation
# suite should bind these vectors to real persistence and authorization seams.
CASES = (
    MappingCase(
        "manual-authorized-approval",
        "tenant-a has an authorized editor; mapping m-a is draft at rev 1",
        "approve m-a rev 1 with current CAS token and matching fingerprint",
        "approved immutable rev 1 and one atomic audit decision",
        "actor, tenant, source, target and fingerprint are revalidated at commit",
    ),
    MappingCase(
        "suggestion-is-untrusted",
        "metadata-only synthetic envelope yields candidate s-a",
        "persist suggestion s-a without a user decision",
        "suggested state with provenance; never effective or approved",
        "provider output cannot perform an approval transition",
    ),
    MappingCase(
        "explicit-suggestion-approval",
        "tenant-a editor reviews suggested immutable rev 2",
        "approve exact revision with its current CAS token",
        "rev 2 approved with actor and provenance retained",
        "approval applies only to the exact revision and schema fingerprint",
    ),
    MappingCase(
        "edit-creates-child-revision",
        "approved rev 3 targets semantic field target-a",
        "change target to target-b",
        "new child revision; rev 3 and its audit history unchanged",
        "no in-place edit or inherited approval",
    ),
    MappingCase(
        "cross-tenant-denied-before-effects",
        "authenticated tenant-a requests tenant-b mapping or source",
        "read, decide, or request an AI suggestion",
        "stable authorization denial and no persistence, audit-success, or dispatch",
        "caller tenant field never grants access",
    ),
    MappingCase(
        "role-cannot-decide",
        "tenant-a actor has read-only role",
        "approve or reject a draft",
        "authorization denial; prior state unchanged",
        "role authorization checked before commit",
    ),
    MappingCase(
        "no-rows-or-secrets-to-provider",
        "request contains row samples, credentials, or unallowlisted metadata",
        "submit suggestion request",
        "fail closed before external dispatch",
        "no sensitive input may leave the trusted boundary",
    ),
    MappingCase(
        "malformed-or-foreign-candidate",
        "provider envelope is malformed or names tenant-b target",
        "validate and persist candidate",
        "reject candidate; no mapping mutation",
        "provider output is untrusted and tenant-scoped",
    ),
    MappingCase(
        "stale-schema-or-source-revision",
        "draft fingerprint or source revision differs from current discovery",
        "approve draft",
        "conflict/stale outcome; mapping remains non-effective",
        "no silent rebind or approval across schema revisions",
    ),
    MappingCase(
        "compare-and-swap-race",
        "two requests hold the same current decision token",
        "concurrently approve and reject the same revision",
        "one transition succeeds; loser conflicts without success audit",
        "single-winner atomic CAS",
    ),
    MappingCase(
        "idempotent-retry-and-conflict",
        "decision already committed with token t-a",
        "repeat identical decision with t-a, then submit opposite decision",
        "identical retry is idempotent; conflicting/stale request fails",
        "no duplicate revision or misleading audit success",
    ),
    MappingCase(
        "transaction-failure-is-atomic",
        "storage fails while writing decision or audit event",
        "approve current draft",
        "error with prior mapping state and audit history intact",
        "revision, decision and audit commit atomically",
    ),
    MappingCase(
        "metadata-size-boundary",
        "allowlisted metadata envelope at configured cap or one unit over",
        "request suggestion",
        "cap accepted for validation; one-over rejected before dispatch",
        "bounded payload and no unbounded provider/log input",
    ),
    MappingCase(
        "ambiguous-empty-unsupported-candidate",
        "candidate set is empty, ambiguous, or uses unsupported target",
        "store suggestion result",
        "retain safe suggested/needs-review outcome or reject; never approve",
        "no guessing from absent or ambiguous metadata",
    ),
    MappingCase(
        "unicode-and-instruction-shaped-label",
        "field label contains unicode or text resembling an instruction",
        "validate and display/store as metadata",
        "preserve safe metadata; treat text only as data",
        "no execution, prompt authority, or unsafe log interpolation",
    ),
    MappingCase(
        "provider-timeout-or-invalid-response",
        "suggestion provider boundary times out or returns invalid output",
        "complete suggestion request",
        "stable failure outcome; no approved mapping or partial mutation",
        "failure is closed and logs contain sanitized codes only",
    ),
)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.case_id)
def test_mapping_v1_case_vectors_are_complete(case: MappingCase) -> None:
    """Every future implementation vector names setup, action and safe outcome."""
    assert case.setup.strip()
    assert case.action.strip()
    assert case.expected.strip()
    assert case.security_boundary.strip()


def test_mapping_v1_case_ids_are_unique_and_synthetic() -> None:
    """Keep test vectors identifiable and free of customer-specific values."""
    ids = [case.case_id for case in CASES]
    assert len(ids) == len(set(ids))
    assert all("tenant-a" in case.setup or "tenant-a" in case.action or "tenant-a" in case.security_boundary for case in CASES)
