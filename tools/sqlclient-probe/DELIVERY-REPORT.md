# R02-PROBE-01 delivery report

- **Scope:** Issue #159 only; isolated SqlClient probe under `tools/sqlclient-probe/`.
- **Base:** verified clean `origin/main` at `ac0ef750d8b3d229889be792281f536a45ecc7bc`.
- **Branch:** `codex/r02-sqlclient-probe`.
- **Agent count:** one Codex agent; no manager/worker delegation.
- **Model/effort:** execution model is GPT-6 per session configuration. A separate High-effort selector was not exposed for verification; no claim that the requested effort setting was selected.
- **Files:** standalone WinForms project, pinned SDK manifest and generated `packages.lock.json`; probe implementation; version/evidence and package instructions; fixture plan; package and runtime license notices.
- **Tests:** fixture cases authored in `TEST-PLAN.md`; all **NOT_RUN**. No test, lint, build, publish, app run, SQL setup, or connection was performed. NuGet restore ran only to generate and audit the dependency lock.
- **Evidence:** verified exact remote base SHA; downloaded official .NET 10.0.405 SDK to temporary storage and matched Microsoft's SHA-512; inspected SqlClient 8.0.0 metadata, stable release notes, package API docs, SNI contents and license, encryption/certificate docs, and GitHub advisory results. NuGet audit initially found CVE-2026-128145 via `Microsoft.Bcl.Cryptography` 10.0.15; explicitly pinning patched 10.0.16 removed the warning on the next restore. See `README.md` for sources.
- **Status/limits:** package lock and NuGet package license inventory are prepared. The app was not built, published, run, linted, or tested; no SQL Server was set up or contacted. Runtime packaging and the actual published-folder notices still need review during a separately authorized Windows publish. This branch is source-prepared and package-locked, not compiled or verified.
- **Next authorized step:** on Windows, perform a separately authorized self-contained `win-x64` publish and isolated synthetic fixture trial, then review the published files and license inventory. Do not use customer credentials or data.

