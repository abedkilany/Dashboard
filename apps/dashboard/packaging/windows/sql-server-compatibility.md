# Windows SQL Server connection compatibility (R02-COMPAT-01)

Status: source implementation and synthetic tests authored; all tests and
packaging validation are **NOT_RUN**. This is not a SQL Server compatibility
certification. The target for this mission is Windows x64; Android is deferred.

## Pinned connector evidence

The app pins `mssql_driver_with_native_tls` 0.5.12 (lockfile package SHA-256
`de4e43b3bab25bcc24f82faf477e82667dffc7bcc8fc5f29b8e76631e26cbcc4`). The
reviewed source uses TDS 7.4 and does not implement TDS 8.0 strict encryption.
Its encryption setting supports `ON` and `NOT_SUPPORTED`; it has no Optional
mode. The app therefore always selects encryption `ON`, keeps peer and
hostname verification enabled, and never retries with weaker settings.

The driver accepts an expected certificate hostname and a PEM trust file. Its
Windows helper uses bundled OpenSSL, not a verified Schannel/Windows Root
Store integration. Default OpenSSL trust paths were not verified for the
packaged app. The app can import one public CA PEM on Windows: Windows
CryptoAPI validates its X.509 structure, CA constraint, current validity,
subject, and SHA-256 fingerprint. The PEM and metadata are kept under
application support using an opaque ID; SQLite stores the ID and fingerprint
bound to the profile's endpoint, database, user, and security policy. Before
connection, the app revalidates the managed file and compares its fingerprint
to the profile-bound value. The user sees the certificate identity and
explicitly confirms that trust scope. Missing, changed, malformed, or expired
material fails closed. No private key is imported, no OS-wide trust store is
changed, and no certificate is accepted without hostname validation.

The connector's only data operations are bounded metadata discovery and
parameterized, capped `SELECT` previews. `ApplicationIntent=ReadOnly` is a
routing hint, not authorization; deployments still require a least-privilege
read-only SQL Server account. The app does not offer named-instance discovery,
Windows integrated authentication, or arbitrary SQL execution in this repair.

## Compatibility limits

No exact SQL Server release, edition, authentication method, Windows build, or
TLS protocol matrix has been verified by a live fixture. No customer address,
credential, data, or screenshot is used. A network connection is not claimed
to work until separately authorized synthetic validation is completed.

The exact handshake cause for the previously reported DB-TLS diagnostic is
unknown. A legacy SSMS profile that does not request encryption is only a
compatibility clue, not proof of the failure cause. Driver exceptions without
a stable recognized type/code remain the generic `connectionFailed` code; raw
driver messages are not shown. In particular, the app does not claim the
Windows system trust store is used by default.

## Scoped synthetic validation plan (NOT_RUN)

After owner authorization for a specific candidate SHA, use an isolated
Windows x64 SQL Server fixture with synthetic data and certificates only.
Record server edition/build, Windows SDK/runtime, driver package hash, app
SHA, certificate fingerprints, and sanitized outcomes. On the server, confirm
the session's `sys.dm_exec_connections.encrypt_option` is `TRUE`; capture a
server-side TLS trace or equivalent fixture evidence that the expected
hostname/chain was validated. Do not capture credentials or customer traffic.

| Fixture case | Expected outcome | Evidence needed |
|---|---|---|
| Trusted CA, matching DNS name, required encryption | Connect; bounded read-only probe succeeds | Server encryption flag plus certificate chain/name evidence |
| Trusted CA, mismatched expected certificate name | Fail before query; stable certificate/TLS diagnostic | Negative handshake evidence; no credentials in logs |
| Untrusted CA, no imported root | Fail closed | Negative handshake evidence |
| Explicitly imported synthetic CA, confirmed exact endpoint/database/user | Connect only after user confirmation; chain and name still validate | Imported fingerprint equals profile binding; server encryption flag |
| Imported file missing, expired, malformed, altered, or profile fingerprint changed | Fail before credential send/connection | Sanitized error; no fallback to default/unverified trust |
| Server refuses TLS or responds with unsupported protocol | Fail closed; no retry with encryption disabled | Handshake trace and generic/specific safe diagnostic |
| Bounded read-only discovery/preview | Only capped SELECT behavior; DML is unavailable in API | Synthetic fixture permissions and query trace |

Certificate parsing and database migration unit/widget tests are authored but
NOT_RUN. Live fixture, on-wire TLS evidence, Windows package install/upgrade,
and startup/persistence validation require separate owner authorization for
the exact candidate revision. No Actions workflow is triggered by this plan.

## Upgrade input

The application manifest and proposed Windows package metadata are prepared
for version 0.1.2. WiX `UpgradeCode`
`{8B7BDAA1-5D77-4A64-AF3D-F7A0AE680B91}` remains unchanged. The package is not
built or installed; upgrade behavior and preservation of existing workspace
data remain to be verified under owner-authorized packaging validation.
