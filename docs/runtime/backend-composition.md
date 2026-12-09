# Backend composition boundary

## Implemented interfaces

`create_app` accepts explicit service ports and a trusted authenticator. When
the authenticator and current membership store are both present, request scope
is installed only after credential verification and an exact active
`(subject_ref, tenant_id)` lookup. `X-Tenant-ID` is a selector only. Missing,
invalid, or unavailable identity or membership dependencies leave request scope
empty, and protected API routes reject the request. The app factory does not
infer a principal, permit a development header, or silently install a sample
service.

`PostgresTenantMembershipStore` reads the current membership table under forced
RLS. The runtime login can only select membership rows and the policy requires
both transaction-local `app.tenant_id` and `app.subject_ref`. Membership
creation, revocation, and tenant provisioning remain administrative
operations. Schema changes run through Alembic with the separate migrator
login; the API does not run migrations.

## Not yet composed

No production identity provider, verifier configuration, or tenant bootstrap
operator has been selected. No durable semantic-model/KPI repository or
analytics query engine is wired into `main.py`; those existing service ports
must be supplied by reviewed adapters. The dashboard layout PostgreSQL adapter
exists, but the complete dashboard service bundle also requires authorized
interaction, visualization, and export adapters. Export and connector secret
resolution must use an approved secret-reference provider; raw credentials
must never enter API settings, requests, logs, Flutter configuration, or
metadata tables.

Therefore the default `app = create_app()` remains liveness-only. Compose is a
database/API development baseline, not a configured product runtime. A ready
runtime still needs deployment-owned authenticator and secret-provider
implementations, membership provisioning, semantic and analytics adapters,
and dashboard service composition. This change does not claim an end-to-end
synthetic runtime, a production-ready authentication system, or acceptance.
