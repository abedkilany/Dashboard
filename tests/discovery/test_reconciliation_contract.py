"""Design-only T03 reconciliation behavior vectors.

No production reconciliation API exists yet. These vectors describe future
synthetic implementation cases; the assertions below validate vector
completeness only and are not runtime behavior tests.
"""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class ReconciliationCase:
    case_id: str
    setup: str
    action: str
    expected: str
    security_boundary: str


# All identities and values are synthetic. Expected outcomes are specifications.
CASES = (
    ReconciliationCase(
        "missing-null-zero-distinct",
        "tenant-alpha has a mapped field with synthetic value states absent, null, and 0",
        "reconcile each value state",
        "missing, null, and numeric zero remain three distinct states; zero is never substituted for missing",
        "tenant scope is retained and no business meaning is inferred",
    ),
    ReconciliationCase(
        "unchanged-field",
        "tenant-alpha source revision 4 and schema fingerprint fp-a still match mapping m-a",
        "reconcile the same discovered field",
        "mapping remains current with its approved revision and provenance unchanged",
        "reconciliation reads only tenant-alpha metadata and values are not sampled",
    ),
    ReconciliationCase(
        "changed-type-or-nullability",
        "field fld-a keeps its name but type or nullability changes under fp-b",
        "reconcile against the prior fp-a mapping",
        "affected mapping becomes stale and non-effective pending explicit review",
        "no automatic target substitution or reapproval",
    ),
    ReconciliationCase(
        "renamed-field",
        "field fld-a named status disappears and synthetic field fld-b named account_status appears",
        "reconcile the changed schema",
        "old mapping is stale; new field is a separate candidate requiring explicit mapping and approval",
        "names alone do not prove semantic identity; no silent rebind",
    ),
    ReconciliationCase(
        "dropped-field",
        "mapped field fld-a is absent from the current supported schema",
        "reconcile the dropped field",
        "mapping is stale and non-effective with a stable missing status",
        "no target substitution and no inherited approval",
    ),
    ReconciliationCase(
        "ambiguous-candidates",
        "prior field fld-a has two plausible synthetic replacements fld-b and fld-c",
        "reconcile the candidate set",
        "state is ambiguous; neither candidate is selected and mapping stays non-effective",
        "an authorized user must make a new explicit decision",
    ),
    ReconciliationCase(
        "source-unavailable",
        "tenant-alpha source revision 4 returns SOURCE_UNAVAILABLE during reconciliation",
        "attempt reconciliation",
        "record unavailable without treating the field as missing or changing approval",
        "do not leak connector diagnostics or cross-tenant metadata",
    ),
    ReconciliationCase(
        "field-reappears-after-drop",
        "previously dropped field fld-a reappears after schema revision 9",
        "reconcile the reappeared field",
        "record reappearance as a new observation; stale mapping remains non-effective until explicit review and approval",
        "historical rejection/staleness is not erased and approval is not restored automatically",
    ),
    ReconciliationCase(
        "source-revision-drift",
        "mapping m-a binds tenant-alpha source revision 4 but current source revision is 5",
        "attempt reconciliation or effective use with revision 4",
        "return stale/conflict state and keep mapping non-effective until explicit reconciliation",
        "never silently rebind across source revisions",
    ),
    ReconciliationCase(
        "schema-fingerprint-drift-at-approval",
        "draft m-a was created under fingerprint fp-a and current discovery reports fp-b",
        "attempt approval using the old revision token",
        "approval fails stale/conflict; no success audit event and no partial mutation",
        "commit-time fingerprint and authorization are rechecked",
    ),
    ReconciliationCase(
        "no-silent-substitution-or-reapproval",
        "approved mapping m-a becomes stale and candidate m-b appears with a similar name",
        "reconcile and request effective mappings",
        "m-a remains non-effective; m-b remains an unapproved draft until a separate explicit decision",
        "no automatic substitution, inherited approval, bulk approval, or reapproval",
    ),
    ReconciliationCase(
        "cross-tenant-reconciliation-denied",
        "tenant-alpha actor guesses tenant-beta mapping m-beta",
        "read or reconcile m-beta using tenant-alpha context",
        "stable non-enumerating denial/not-found outcome with no state or audit-success change",
        "tenant identity comes from trusted authenticated context",
    ),
)


def test_reconciliation_vectors_are_complete_design_cases() -> None:
    """Each future behavior vector names setup, action, outcome, and boundary."""
    for case in CASES:
        assert case.case_id.strip()
        assert case.setup.strip()
        assert case.action.strip()
        assert case.expected.strip()
        assert case.security_boundary.strip()


def test_reconciliation_vector_ids_and_tenant_names_are_synthetic() -> None:
    ids = [case.case_id for case in CASES]
    assert len(ids) == len(set(ids))
    allowed_tenants = {"tenant-alpha", "tenant-beta"}
    for case in CASES:
        context = " ".join((case.setup, case.action, case.expected, case.security_boundary))
        assert set(re.findall(r"\btenant-[a-z]+\b", context)) <= allowed_tenants
