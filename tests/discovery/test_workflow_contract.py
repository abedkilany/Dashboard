"""Design-only P03-T05 synthetic end-to-end workflow vectors.

The discovery, mapping, reconciliation, and lineage APIs are not yet available
as an integrated runtime. This file specifies future synthetic workflows only.
Its assertions validate vector completeness and are not runtime behavior
evidence. Status: NOT_RUN.
"""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class WorkflowCase:
    case_id: str
    setup: str
    action: str
    expected: str
    security_boundary: str


# Synthetic identities and outcomes only; no live provider/source is implied.
CASES = (
    WorkflowCase(
        "discover-to-approved-lineage",
        "tenant-alpha owner has granted metadata access to synthetic source src-alpha rev 7 and target metric-alpha",
        "discover object obj-accounts; create manual mapping draft m-alpha; explicitly approve exact rev 1; reconcile matching fingerprint fp-a; request lineage",
        "catalog metadata binds to object/field identity; draft remains non-effective until approval; matching reconciliation preserves approved state; lineage carries source, revisions, fingerprint, actor and audit provenance",
        "discovery reads metadata only; no source rows are fetched, written, or sent externally; every step is tenant scoped",
    ),
    WorkflowCase(
        "suggestion-remains-draft-until-approval",
        "tenant-alpha has a minimized synthetic metadata envelope and an authorized reviewer",
        "create a suggestion candidate without external provider access, then inspect before any explicit approval",
        "candidate is untrusted suggested/draft state and absent from effective lineage until a reviewer approves that exact immutable revision",
        "no auto approval, confidence approval, inherited approval, row sample, credential, or secret disclosure",
    ),
    WorkflowCase(
        "approved-mapping-with-schema-drift",
        "approved mapping m-alpha rev 2 binds source rev 7 and fingerprint fp-a; next discovery reports fp-b",
        "reconcile and request effective lineage and impact",
        "m-alpha is stale/non-effective; impact names affected target; prior revision remains historical pending explicit review and new approval",
        "no silent field or target substitution and no automatic reapproval",
    ),
    WorkflowCase(
        "source-revision-drift-before-approval",
        "draft m-alpha was created from src-alpha rev 7 but current source revision is 8",
        "attempt to approve using the old revision and fingerprint",
        "stable stale/conflict outcome, no effective lineage, no success audit event or partial decision write",
        "source ownership, current revision, grant, and fingerprint are rechecked at commit",
    ),
    WorkflowCase(
        "unavailable-source-preserves-state",
        "approved mapping m-alpha rev 2 is current before source reports SOURCE_UNAVAILABLE",
        "run reconciliation, then inspect mapping and lineage state",
        "unavailable is distinct from absent or missing; prior decision is preserved as historical and no inferred zero or replacement is emitted",
        "stable sanitized status only; no cross-tenant data or driver diagnostic leakage",
    ),
    WorkflowCase(
        "cross-tenant-workflow-denied",
        "tenant-alpha actor guesses tenant-beta source src-beta, mapping m-beta, and target metric-beta identifiers",
        "discover, create, approve, reconcile, or request lineage under tenant-alpha context",
        "each unauthorized path returns a stable non-enumerating denial/not-found result with no metadata, mutation, or success audit",
        "tenant context is trusted and server derived; caller tenant values confer no access",
    ),
    WorkflowCase(
        "continuation-replay-scope-change",
        "tenant-alpha obtains continuation token tok-alpha for source src-alpha rev 7 and schema schema-a",
        "replay token against tenant-beta, another source/revision, a different filter, or after grant revocation",
        "replay is rejected or safely reauthorized without skipping into or exposing unrelated catalog results",
        "continuation is bound to authorized scope/request/revision or equivalent fail-closed state; revocation is rechecked",
    ),
    WorkflowCase(
        "discovery-never-reads-or-writes-source-rows",
        "synthetic source has metadata grants and a separate row-read permission boundary",
        "run catalog discovery and prepare a mapping suggestion envelope",
        "only allowlisted schema metadata is returned or considered; source row read count and source write count remain zero",
        "metadata grant does not imply row-read permission; no row samples or mutation statements are issued",
    ),
    WorkflowCase(
        "audit-atomicity-on-approval-failure",
        "draft m-alpha rev 1 is ready for approval but audit persistence fails transactionally",
        "approve exact revision and then query mapping state and audit history",
        "mapping remains draft/non-effective and no approval-success audit event is committed",
        "revision, decision and audit compose atomically; error response contains sanitized identifiers only",
    ),
    WorkflowCase(
        "rejection-and-stale-draft-never-enter-lineage",
        "tenant-alpha has rejected draft m-reject and stale draft m-stale for metric-alpha",
        "reconcile both and request effective lineage plus authorized history",
        "neither mapping is effective; safe historical decisions and stale reasons remain distinguishable",
        "tenant scoping and audit redaction apply to active and historical views",
    ),
    WorkflowCase(
        "missing-null-zero-preserved-through-workflow",
        "synthetic discovery and reconciliation include absent, null, and numeric zero values",
        "map metadata, reconcile each state, and inspect lineage impact",
        "missing, null, and zero remain distinct end to end; no missing value becomes zero and no inferred semantic target is approved",
        "schema-only discovery does not sample rows; any future value handling remains separately authorized and tenant scoped",
    ),
    WorkflowCase(
        "drift-impact-keeps-other-tenant-isolated",
        "tenant-alpha and tenant-beta have similarly named synthetic fields but distinct source and mapping identities",
        "change tenant-alpha schema fingerprint and request impact report",
        "only tenant-alpha affected mappings and derived targets appear; tenant-beta lineage is unchanged and absent from response",
        "impact traversal is constrained by tenant, source, and revision identity",
    ),
)


def test_workflow_vectors_are_complete_design_cases() -> None:
    """Each future integrated workflow vector states setup, action and outcome."""
    for case in CASES:
        assert case.case_id.strip()
        assert case.setup.strip()
        assert case.action.strip()
        assert case.expected.strip()
        assert case.security_boundary.strip()


def test_workflow_vector_ids_and_tenant_names_are_synthetic() -> None:
    ids = [case.case_id for case in CASES]
    assert len(ids) == len(set(ids))
    allowed_tenants = {"tenant-alpha", "tenant-beta"}
    for case in CASES:
        context = " ".join((case.setup, case.action, case.expected, case.security_boundary))
        assert set(re.findall(r"\btenant-[a-z]+\b", context)) <= allowed_tenants
