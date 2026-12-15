# Probe fixture plan

Assignment: R02-PROBE-01. These are test cases to perform only after a separately authorized Windows build. Every case is **NOT_RUN**; no fixture, SQL Server, or connection was started for this assignment.

| Case | Synthetic fixture | Expected evidence | Status |
|---|---|---|---|
| Trusted certificate | Isolated SQL Server endpoint with a certificate trusted by the test machine; least-privileged read-only login | Required mode connects; fixed scalar probe returns `1`; result says encryption was requested and makes no negotiated-state claim | NOT_RUN |
| Untrusted certificate | Isolated endpoint whose certificate chains to an untrusted test root | Connection fails closed; sanitized TLS certificate/handshake code; no trust bypass or retry | NOT_RUN |
| Certificate name mismatch | Isolated endpoint with a trusted certificate for a different server name | Connection fails certificate validation; sanitized TLS code; no name override | NOT_RUN |
| Unreachable endpoint | Local test endpoint/port that refuses connections | Fixed network diagnostic code; no raw exception text | NOT_RUN |
| Bad login | Isolated SQL Server with an intentionally invalid synthetic login | `LOGIN_FAILED`; no raw provider message or credentials displayed | NOT_RUN |
| Optional legacy diagnostic | Loopback-only synthetic endpoint configured to require client-side optional encryption behavior | Explicit confirmation required before credential send; UI says Optional; no production credentials/data; result does not claim negotiated state | NOT_RUN |
| Read-only constant probe | Isolated trusted endpoint with a least-privileged account that can connect and execute the constant scalar | `SELECT CAST(1 AS int)` returns `1`; verify from fixture configuration that no other statement is issued | NOT_RUN |

The assignment forbids running these tests, lint, build, publish, app behavior checks, or SQL setup. Do not change statuses without separately authorized evidence.
