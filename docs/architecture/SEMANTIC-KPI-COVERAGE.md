# Semantic and KPI composed-test coverage

**Task:** `P05-T05-L01` (15 points).  
**Status:** composed synthetic test specifications authored and reviewed against this map.  
**Execution:** **NOT_RUN**. This delivery adds tests and coverage documentation only.

`tests/analytics/test_semantic_kpi_composition.py` composes the semantic model,
versioned KPI catalog, explicit result provenance and `SemanticApiService`
against in-memory synthetic ports. It adds no implementation and does not edit
the task-specific semantic, KPI, result, API, or existing test modules. All
identifiers and values are synthetic.

## Requirement coverage map

| Requirement ID | Frozen requirement | Authored case(s) |
|---|---|---|
| `P05-T05-COMP-01` | A compatible KPI revision remains bound to the semantic measure and matching aggregation. | `test_compatible_kpi_versions_remain_bound_to_semantic_measure` |
| `P05-T05-COMP-02` | A KPI whose aggregation diverges from its referenced semantic measure is identified as incompatible. | `test_cross_definition_spec_rejects_a_kpi_aggregation_mismatch` |
| `P05-T05-VALUE-01` | KPI execution preserves value, missing, null, invalid, unavailable and stale states. | `test_kpi_execution_result_preserves_value_state_and_lineage` (parameterized) |
| `P05-T05-PROV-01` | Execution preserves model/data/source revisions, lineage IDs and observation time. | `test_kpi_execution_result_preserves_value_state_and_lineage` (parameterized) |
| `P05-T05-AUTH-READ-01` | Denied semantic-model and KPI reads make zero operation-provider calls. | `test_denied_semantic_actions_make_zero_operation_provider_calls` (`read_model`, `read_kpi`) |
| `P05-T05-AUTH-DEFINE-01` | Denied model/KPI definition writes make zero operation-provider calls. | `test_denied_semantic_actions_make_zero_operation_provider_calls` (`define_model`, `define_kpi`) |
| `P05-T05-AUTH-EXEC-01` | Denied KPI execution makes zero operation-provider calls. | `test_denied_semantic_actions_make_zero_operation_provider_calls` (`execute_kpi`) |
| `P05-T05-AUTH-OWNER-01` | Tenant owner metadata mismatch fails before definition persistence. | `test_mismatched_owner_metadata_fails_before_definition_provider_call` |
| `P05-T05-AUTH-FAIL-01` | Policy outage or non-boolean allow fails closed before operation-provider access. | `test_authorization_failure_or_malformed_allow_fails_closed_before_provider_call` (parameterized) |
| `P05-T05-AUTH-SCOPE-01` | Invalid scope is denied before authorization or operation-provider calls. | `test_invalid_scope_fails_before_authorization_and_operation_providers` |

`SemanticApiService` performs current resource/action authorization before its
operation port. The composed permission cases assert zero calls to that
operation/data provider on denial; authorization itself must be called to make
the denial decision, except when the supplied scope is invalid. The cross-
definition invariant is expressed as a test-side composition assertion because
the current semantic API/definitions do not provide a registry-level
cross-reference validator. That enforcement remains an explicit integration
follow-up rather than an implication of the standalone model validations.

Existing task-specific coverage remains in
`tests/analytics/test_semantic.py`, `test_kpi.py`, and
`test_semantic_result.py`; this new module adds cross-component paths only. No
tests, discovery, build, lint, typecheck,
benchmark, CI, database, or source operation was performed.
