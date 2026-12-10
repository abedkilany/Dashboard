# Single-main repository policy — 2026-12-10

Owner decision: main is the single permanent source of truth. The consolidation commit e652fd8e727086133c84813bf1d3c560d0852d9d preserves both the previously verified product history and the prior main workflow history. The product files were preserved byte-for-byte; twelve reporting-only overlaps use the prior main versions.

Historical branches are not automatically merged into the product. Before deletion, their exact tips must either be reachable from main or preserved as verified archive tags. The owner-only manual cleanup workflow performs an atomic deletion with explicit expected branch tips and aborts if the branch inventory changes. No tests, builds, product acceptance or commercial release are implied by consolidation.

The legacy owner-inbox publisher is archived outside the active workflows because it writes a separate reports/owner-inbox branch. Historical records are preserved. Do not restart that publication or create permanent integration/reporting branches without owner approval. Temporary task branches require owner authorization, must be reconciled to main, and must be removed after delivery. Existing owner-only test/build authorization and synthetic-data restrictions remain in force.
