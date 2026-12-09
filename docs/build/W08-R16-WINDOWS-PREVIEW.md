# W08-R16 Windows preview build decision

Source target: `apps/dashboard/lib/main_preview.dart`, Windows x64 Release,
version 0.1.0+1. Explicit synthetic data only, English default; normal
`lib/main.dart` remains fail-closed and unchanged. No backend deployment,
customer connection, credentials, installer, signing or production release.

Windows Flutter SDK provenance (official metadata reviewed 2026-12-08):
- Flutter 3.50.2 stable, revision 7ba05ddf9b7af365a5d690bd7c42718d74a17a75
- Bundled Dart 3.14.2, x64.
- Archive: https://storage.googleapis.com/flutter_infra_release/releases/stable/windows/flutter_windows_3.50.2-stable.zip
- SHA-256: 66e36808bef44e7eea605e13cb18e809ff6529d4fbda8bb330a0a1e6603775e8
- Metadata: https://storage.googleapis.com/flutter_infra_release/releases/releases_windows.json
- Existing pubspec.lock SHA-256: f089c36d48b748252289c9594e183c826c56592723ec942ca93d3e9a0f0585c4.

Host candidate: GitHub-hosted windows-2022 (VS 2022 desktop C++ workload).
Inspect and record actual runner image, Visual Studio installation version,
bundled CMake, MSVC toolset, and installed SDK versions. Hosted images
are mutable; do not represent an image label as a reproducible pin.
Require an explicitly approved inventory fingerprint before build; reject
drift. Record actual CMake-selected SDK/compiler after configure/build.

First run is preflight only. No tests, SDK download, application build or
artifact publication in preflight. A subsequent owner-authorized build
uses the exact reviewed source and approved inventory, verifies archive
hash and SDK versions, resolves the locked dependencies, compiles the
explicit preview target, and records output evidence. New focused preview
entrypoint test authored, NOT_RUN; not implicitly executed with the build.

The public repository's legal/redistribution, signing and production gates
remain open. No Windows binary is uploaded to public Actions artifacts
until the distribution/notice gate is resolved or an authorized private
delivery location is established. First compile is an engineering preview,
not a signed installer or final product acceptance.
