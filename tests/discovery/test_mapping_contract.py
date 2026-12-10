"""Versioned behavioral test vectors for mapping contract v1.

Design-only: the implementation is hard-gated on P03-T01-L01 and
P01-T05-L01. These named cases are not runnable against production code yet;
they specify outcomes for the eventual adapter/API tests and use synthetic data.
Do not interpret these vectors as evidence of implemented behavior.
"""

from dataclasses import dataclass
import re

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
        "mapping decision authorizer grants mapping.approve to current tenant-a subject for m-a rev 1 and target-a",
        "approve m-a rev 1 with current CAS token and matching fingerprint",
        "approved immutable rev 1 and one atomic audit decision",
        "subject, tenant, source/revision, mapping/revision, target and fingerprint are revalidated at commit",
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
        "authorizer grants mapping.approve to current tenant-a subject for source rev 4, mapping m-a rev 2 and target-a",
        "approve that exact suggested revision with its current CAS token",
        "rev 2 approved with actor and provenance retained",
        "commit rechecks the exact subject/tenant/source/revision/mapping/revision/target/action tuple and schema fingerprint",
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
        "tenant-a subject has no mapping.approve or mapping.reject grant",
        "approve or reject a draft",
        "authorization denial; prior state unchanged",
        "authorization comes from the server-side action authorizer, not a role label",
    ),
    MappingCase(
        "role-labels-do-not-grant-actions",
        "tenant-a actor presents owner/editor labels but authorizer has no decision grant",
        "attempt mapping.approve and mapping.reject using caller role labels",
        "both actions are denied unless authoritative policy independently grants each action",
        "caller role/owner labels are never authority; labels matter only as authorizer policy inputs",
    ),
    MappingCase(
        "role-revoked-before-commit",
        "tenant-a subject loses mapping.approve after reading a draft",
        "submit approval after role revocation",
        "authorization denial and unchanged mapping state",
        "current mapping.approve grant is rechecked for subject and exact resource tuple at commit",
    ),
    MappingCase(
        "decision-grant-bound-to-resource-tuple",
        "authorizer grants mapping.approve for tenant-a source rev 4 mapping m-a rev 1 target-a",
        "attempt approval for source rev 5, mapping rev 2, or target-b",
        "each resource-tuple mismatch is denied without state change",
        "a grant cannot be replayed across source, mapping revision, or platform target",
    ),
    MappingCase(
        "target-missing-or-unauthorized",
        "tenant-a mapping references a missing or foreign semantic target",
        "create or approve mapping to that target",
        "stable validation/authorization denial and no effective mapping",
        "target ownership and current catalog membership are checked server-side",
    ),
    MappingCase(
        "list-and-get-do-not-enumerate-foreign-mappings",
        "tenant-a requests a guessed tenant-b mapping ID in list/get",
        "read mapping metadata or decision history",
        "non-enumerating denial/not-found outcome without foreign metadata",
        "tenant scope applies to collection and item lookup paths",
    ),
    MappingCase(
        "approval-does-not-inherit-or-bulk-approve",
        "tenant-a has multiple suggested and child mapping revisions",
        "approve one revision, then request an implicit bulk or inherited approval",
        "only the exact individually reviewed revision changes state",
        "approval is explicit per immutable revision; no implicit propagation",
    ),
    MappingCase(
        "replay-after-newer-revision",
        "mapping rev 2 exists after rev 1 decision token was issued",
        "replay rev 1 approval using its old token",
        "stale conflict; rev 2 and its audit trail remain unchanged",
        "old decision token cannot affect a later revision",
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
        "audit-and-reason-redaction",
        "rejection reason or provider output contains synthetic secret-like text",
        "reject mapping and inspect public error/audit representation",
        "safe reason code and identifiers only; raw input is absent",
        "no secrets, raw provider text, or unsafe control content in logs/audit",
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
    allowed_synthetic_tenants = {"tenant-a", "tenant-b"}
    for case in CASES:
        context = " ".join(
            (case.setup, case.action, case.expected, case.security_boundary)
        )
        mentioned_tenants = set(re.findall(r"\btenant-[a-z]+\b", context)) - {"tenant-scoped"}
        assert mentioned_tenants <= allowed_synthetic_tenants
