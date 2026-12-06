# Backend packaging definition (W07 P08-T02 preparation)

**Status:** implementation definition only; no install, build, validation, or
deployment was run. The task remains subject to P08-T01 review. This document
does not claim Windows support or dependency license clearance.

## Inputs and reproducibility boundary

`pyproject.toml` declares Python `>=3.11`. The six direct runtime dependencies
and two direct development dependencies, their declared ranges and versions in
`uv.lock` are summarized in [`dependencies.toml`](../../packaging/backend/dependencies.toml).
The lock contains package hashes and platform wheel records. Build inputs must
use the lock in frozen mode; do not independently pin a second set of
transitive versions. The summary is informative and must be updated alongside
the project metadata and lockfile.

The existing [Dockerfile](../../Dockerfile) is the reproducible Linux service
definition: Python `3.12.11-slim-bookworm` and uv `0.8.22` are digest pinned,
`uv sync --frozen --no-dev` installs the runtime set, and the image runs
Uvicorn as UID `65532`. [`container.toml`](../../packaging/backend/container.toml)
records these exact inputs and command. [`compose.yaml`](../../compose.yaml)
is a synthetic development stack pinned to `linux/amd64`; it is not a
production service definition. None of these inputs has been built or
validated in this task.

## Windows service boundary

[`windows-service.toml`](../../packaging/backend/windows-service.toml) records
a proposed Windows x64 service target and the known gaps. The application
command uses the existing Uvicorn entry point and the same frozen Python
dependency lock, but the repository does not select a Windows SCM-compatible
service host. Python installer hash, service host/version/license, secret
integration, upgrade and rollback policy are unresolved. The pinned Linux
container image does not provide native Windows service support. No Windows
installer or service package is produced by this definition; do not claim
Windows deployment support until an owner-assigned deployment reviewer closes
those inputs and reviews service lifecycle, identity, logs, secrets, upgrades,
and rollback.

## License and notices

The lock-tied metadata inventory in
[`licenses.toml`](../../packaging/backend/licenses.toml) records all 31 lock
package rows, including the local project row, with exact locked versions,
official PyPI JSON URLs (or the repository metadata path), and the specific
metadata field reported. Where PyPI publishes an SPDX license expression it
is captured as such; a legacy/free-form `license` field is recorded as a
reported value and is not silently upgraded into an expression. Missing
metadata is marked unknown. The PyPI `license_files` list names release files,
but those files were not downloaded or reviewed in this inventory.

Metadata is an inventory input, not legal approval. The repository has no
project open-source license grant (`README.md` and `docs/CONSTITUTION.md`),
which does not determine third-party obligations. The prior license debt
`R-04-01` in `docs/roadmap/phase-01-risk-debt-register.md` remains open; W01
manager must assign a distribution/license reviewer. Required notices and
attribution are not yet audited or bundled, and no SPDX/SBOM artifact has been
generated. In particular, the `psycopg-binary` PyPI expression conflicts with
repository connector guidance about the bundled native components; this is
flagged for exact-release-file review, not resolved by choosing either source.
No legal compatibility or redistribution conclusion is inferred here.

## Required follow-up before distribution or Windows support

1. Assign the distribution/license and Windows deployment reviewers.
2. Review every direct and transitive package in the exact lock for license,
   notice obligations, and bundled native components; resolve missing or
   conflicting metadata and publish the reviewed inventory and notices.
   Generate and review the selected SPDX/SBOM format.
3. Decide supported backend OS, architecture and Python versions. For Windows,
   select and pin an SCM service host and Python installer with integrity
   evidence; define least-privilege service identity, secret delivery,
   logging, startup/readiness, upgrade and rollback behavior.
4. Keep Flutter desktop packaging separate from backend service packaging.
   Flutter desktop output does not install or supervise the Python API.
5. Obtain the required owner authorization before any build, test, lint,
   typecheck, package validation, or deployment command. All such evidence
   remains `NOT_RUN` for this delivery.
