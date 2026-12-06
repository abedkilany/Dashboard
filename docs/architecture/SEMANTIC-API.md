# Versioned semantic API

**Task:** `P05-T04-L01` (20 points).  
**Execution:** synthetic contract cases authored; `NOT_RUN`.  
**Engine:** not selected.

The semantic HTTP surface is versioned under `/api/v1` and delegates storage
and calculation to engine-neutral operation ports. A missing API service,
authorization policy, or operation backend fails closed. The route layer does
not infer identity or tenant scope from request parameters: trusted
authentication and current tenant-membership middleware must install a
`TenantScope` on server-side request state. Until that middleware is composed,
semantic requests return a stable authentication error.

## Routes

| Method and path | Operation | Required action |
|---|---|---|
| `GET /api/v1/semantic/models/{model_id}` | Read a semantic model | `read` |
| `PUT /api/v1/semantic/models/{model_id}` | Define a semantic model | `define` |
| `GET /api/v1/kpis/{kpi_id}/versions/{version}` | Read an immutable KPI revision | `read` |
| `PUT /api/v1/kpis/{kpi_id}/versions/{version}` | Define a KPI revision | `define` |
| `POST /api/v1/kpis/{kpi_id}/versions/{version}/execute` | Execute a KPI revision | `execute` |

Every action checks current server-side resource policy using the resolved
tenant scope, resource type and ID, and action before calling the operation
port. The operation port receives the same `TenantScope` and must enforce
tenant scoping itself. Read denial and absence share a 404 response so callers
cannot enumerate protected resources. Define and execute denials return 403.
KPI owner fields describe attribution only. Tenant or user owner metadata does
not create a grant; separate current policy approval is required, and tenant
or user ownership must agree with the resolved caller context.

PUT body IDs and versions must exactly match their path values. KPI revisions
remain immutable: conflicting revisions are reported as conflicts by the
operation adapter. PUT bodies are parsed from raw JSON in Pydantic JSON mode,
so standard JSON enum strings, arrays for tuple fields, and supported scalar
representations validate under strict domain models. Duplicate object keys,
nonstandard constants such as NaN, malformed JSON and ambiguous scalar types
are rejected with a safe 422 before authorization or provider calls.

Provider responses are revalidated before they leave the service. Model IDs,
KPI IDs and immutable KPI revisions must match the authorized request. KPI
definition and execution require the pinned semantic model revision and the
engine-neutral compatibility validator. Execution returns `SemanticResult`
bound to the exact KPI ID/version and semantic model ID/revision while
preserving value, missing, null, invalid and unavailable states plus freshness
and provenance. Missing compatibility wiring and malformed provider identity
fail closed with a stable unavailable response.
The API does not accept SQL, source-column names, engine selectors or a client
tenant ID.

## Error response

Errors have this stable envelope and contain no backend prose:

```json
{
  "error": {
    "code": "ACCESS_DENIED",
    "message_key": "errors.access.denied",
    "params": {},
    "request_id": "server-generated-id",
    "retryable": false
  }
}
```

Clients localize using `message_key` and typed `params`; they must not parse
backend message text. Every response has the same server-generated request ID
in `X-Request-ID` and the error envelope. Status mappings use the shared
`dashboard_api.errors.ERRORS` registry: 401 authentication required, 403
access denied, 404 resource absent or concealed, 409 version conflict, 422
validation failed, and retryable 503 service unavailable. Validation failures
do not echo client values or parser diagnostics. English presentation strings
are not embedded in the response contract; semantic labels and formats use
stable localization keys such as `semantic.orders` and `kpi.orderCount`.

## Composition boundary and evidence

`create_app` registers the routes. The application composition root must
provide a `SemanticApiService` backed by a current resource authorization
policy and tenant-scoped operation adapters. No production persistence,
authentication middleware, execution engine or default allow policy is added
here. Without the required composition, the service returns 503 or the missing
trusted scope returns 401. This keeps absent infrastructure fail-closed.

`tests/test_semantic_api.py` specifies synthetic route, localization-key,
request-ID, tenant-scope, distinct read/define/execute authorization, owner
metadata, version-path consistency and backend-error privacy behavior. Cases
are authored only; execution remains **NOT_RUN**.
`tests/test_semantic_json_contract.py` covers JSON-mode enum/tuple/scalar
acceptance, malformed and ambiguous payload rejection, safe 422 envelopes and
zero provider calls on invalid requests. `tests/analytics/test_semantic_api_identity.py`
covers provider identity, revision and execution provenance mismatches. All
these regression specifications remain **NOT_RUN**.

### Wire compatibility

The existing `/api/v1/kpis/{kpi_id}/versions/{version}/execute` response retains its original scalar JSON representation (numbers, booleans, strings and null, with Decimal/date/datetime serialized as text). Internal dashboard DTOs and the new dashboard export format use the explicitly tagged lossless scalar contract; they are not silently substituted for the v1 HTTP response. The v1 response model documents the legacy schema. No public API version was removed.
