# Flutter SDK maintenance policy

Lead engineering decision in response to owner request for continuously current Flutter, 2026-12-04.

- At initial provisioning select the latest officially published Flutter stable release from https://docs.flutter.dev/install/archive; record exact version, framework revision, bundled Dart version, OS/architecture and source. Pin identical Flutter release/revision across cloud workers, CI and local development; record any platform-specific tooling differences. Commit the version manifest and application dependency lockfiles. Never resolve a floating stable channel on every build.
- Monitor official stable releases automatically using metadata only; report latest stable, pinned version, publication/check timestamps, upgrade availability and stale/error state on project dashboard. No automatic SDK installation, upgrades, dependency changes, builds or tests.
- Manager assesses release notes, security fixes, compatibility, migrations and package constraints. Prepare isolated upgrade branch, update manifest/lockfiles and document impact/rollback. Lead coordinates upgrade timing; no routine owner decision unless material tradeoff/policy conflict. Prefer regular small upgrades and prioritize security patches. Do not use beta/master without documented approval.
- All validation, compatibility tests, builds used as validation and benchmarks require personal explicit owner authorization under Operating Rule 6. Do not activate new baseline as verified or merge an upgrade as accepted without applicable authorized evidence and lead review. Keep previous pinned version usable for rollback. Never silently upgrade one worker or CI.
- Preflight may inspect installed versions and official release metadata; it does not authorize installing or upgrading SDK or executing application tests.

References: https://docs.flutter.dev/install/upgrade and https://docs.flutter.dev/install/archive.
