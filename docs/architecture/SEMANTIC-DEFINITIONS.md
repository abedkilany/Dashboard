# Engine-neutral semantic definitions

**Task:** `P05-T01-L01` (20 points).  
**Status:** definitions and synthetic tests authored for manager review.  
**Execution:** **NOT_RUN**. No engine or source mapping has been selected.

`src/dashboard_api/analytics/semantic.py` defines typed semantic dimensions,
measures, entities, relationships and an immutable, positively numbered model
revision. It complements the
opaque `field_id` query contract in `analytics/contracts.py`; it does not add a
query planner, storage adapter, source connector, authorization path or
source-to-analytics mapping.

Definition IDs are stable opaque identifiers and display text is represented by
stable `label_key` message keys, so localization does not change semantic
identity. A `field_id` identifies a field in the analytical contract. No source
column label, SQL expression, or engine-specific syntax is accepted in these
definitions. Mapping a business definition to a source column requires a
separate controlled mapping and approval layer; this task makes no inference
from column spelling.

The model validates unique identifiers, typed decimal shape, valid aggregation
result types and relationship endpoints/key-type compatibility. Relationship
cardinality is explicit. Measures use the existing allowlisted aggregate
operations; arbitrary formulas and distinct-count semantics are deferred until
their requirements and execution semantics are defined.

Every model revision is identified by its stable `model_id` and positive
`revision`; changing definitions creates a new revision. KPI definitions pin
both values, so a KPI cannot silently resolve against a different semantic
context.

`tests/analytics/test_semantic.py` covers synthetic valid definitions,
relationship endpoints and type compatibility, identifier uniqueness,
aggregation constraints, physical-label rejection and decimal boundaries.
Tests were authored but not executed: **NOT_RUN**. All examples are synthetic;
no source or live data was accessed.
