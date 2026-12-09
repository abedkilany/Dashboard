"""Design-only T04 lineage and drift-impact behavior vectors.

No production lineage API exists yet. These vectors specify future synthetic
cases; assertions validate vector completeness only and are not runtime
behavior tests.
"""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class LineageCase:
    case_id: str
    setup: str
    action: str
    expected: str
    security_boundary: str


# Synthetic identifiers only; outcomes are specifications, not implementation proof.
CASES = (
    LineageCase(
        "approved-lineage-provenance",
        "tenant-alpha has approved mapping m-a rev 3 from source src-a rev 4, object obj-a, field fld-a and fingerprint fp-a",
        "request effective lineage for semantic target metric-a",
        "lineage records tenant, source/revision, object/field, fingerprint, mapping revision, approval actor/time, and target",
        "all reads are tenant-qualified and audit provenance contains no secrets or row samples",
    ),
    LineageCase(
        "schema-drift-impact",
        "fingerprint fp-b replaces fp-a for object obj-a used by mapping m-a and derived metric-a",
        "record schema-change impact",
        "impact identifies affected mapping and derived target and marks effective lineage stale/non-effective",
        "no other tenant lineage is exposed and no replacement is inferred",
    ),
    LineageCase(
        "source-revision-impact",
        "effective lineage for src-a binds source revision 4 and current source revision becomes 5",
        "request active lineage and drift impact",
        "revision-4 lineage remains historical; current effective use is blocked pending explicit reconciliation",
        "no silent source rebinding or approval restoration",
    ),
    LineageCase(
        "draft-excluded-from-effective-lineage",
        "mapping m-d is draft at revision 1 for target metric-a",
        "query effective lineage and full history",
        "m-d is absent from effective lineage but visible as a non-effective draft in authorized history",
        "tenant scope applies to both active and historical queries",
    ),
    LineageCase(
        "rejected-excluded-from-effective-lineage",
        "mapping m-r is rejected at revision 2 with sanitized reason code reason-a",
        "query effective lineage and full history",
        "m-r is excluded from effective lineage; authorized history retains only safe decision metadata",
        "raw reason text, provider output, secrets, and row values are not logged or returned",
    ),
    LineageCase(
        "superseded-excluded-from-effective-lineage",
        "approved mapping m-old rev 2 has child m-new rev 3 and m-old is superseded",
        "query effective lineage and revision history",
        "only currently approved effective revision is active; superseded revision remains historical and does not inherit approval",
        "approval is evaluated per exact revision and tenant",
    ),
    LineageCase(
        "stale-approved-mapping-non-effective",
        "approved mapping m-a rev 3 no longer matches source revision or schema fingerprint",
        "query active lineage before reapproval",
        "m-a is marked stale/non-effective and remains available only as authorized history",
        "no automatic reapproval or target substitution",
    ),
    LineageCase(
        "cross-tenant-lineage-isolation",
        "tenant-alpha actor guesses tenant-beta target metric-b or mapping m-b",
        "read lineage, impact, or history under tenant-alpha context",
        "stable non-enumerating denial/not-found outcome without tenant-beta metadata",
        "trusted tenant context scopes collection and item lookups",
    ),
    LineageCase(
        "duplicate-edge-idempotency",
        "the same approved mapping event m-a rev 3 is observed twice for one source-field-to-target edge",
        "build lineage graph twice from identical revisioned evidence",
        "one canonical edge is represented; duplicate input does not duplicate lineage or impact counts",
        "deduplication key includes tenant, source revision, mapping revision, and endpoints",
    ),
    LineageCase(
        "cycle-detection",
        "synthetic derived targets metric-a and metric-b form a proposed cycle through edges e-a and e-b",
        "validate or materialize the lineage graph",
        "cycle is reported as invalid with stable identifiers; no cyclic effective graph is published",
        "cycle reporting is scoped to the authorized tenant and does not expose unrelated graph nodes",
    ),
    LineageCase(
        "parallel-valid-edges-preserved",
        "two distinct approved mapping revisions connect different source fields to the same target metric-a",
        "materialize lineage edges",
        "both distinct provenance edges remain visible and are not collapsed by target-only deduplication",
        "edge identity includes full tenant/source/object/field/mapping revision provenance",
    ),
    LineageCase(
        "unsupported-and-absent-impact-distinct",
        "schema relationship is unsupported in one observation and absent in another",
        "produce lineage impact status for each observation",
        "unsupported and absent remain distinct statuses; neither is treated as a valid zero-edge relationship",
        "status does not trigger inferred mapping or approval",
    ),
)


def test_lineage_vectors_are_complete_design_cases() -> None:
    """Each future behavior vector names setup, action, outcome, and boundary."""
    for case in CASES:
        assert case.case_id.strip()
        assert case.setup.strip()
        assert case.action.strip()
        assert case.expected.strip()
        assert case.security_boundary.strip()


def test_lineage_vector_ids_and_tenant_names_are_synthetic() -> None:
    ids = [case.case_id for case in CASES]
    assert len(ids) == len(set(ids))
    allowed_tenants = {"tenant-alpha", "tenant-beta"}
    for case in CASES:
        context = " ".join((case.setup, case.action, case.expected, case.security_boundary))
        assert set(re.findall(r"\btenant-[a-z]+\b", context)) - {"tenant-qualified"} <= allowed_tenants
