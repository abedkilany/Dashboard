# W07 Windows application packaging proposal

Status: **definitions only; owner gates open**. This note and
[`package.yaml`](../../apps/dashboard/packaging/windows/package.yaml) describe
candidate packaging inputs. They are not a runnable packager, installer, or
release approval. No Windows runner has been generated or built in this task.

## Recorded Flutter and Dart baseline

The repository pins Flutter `3.50.2`, framework revision
`7ba05ddf9b7af365a5d690bd7c42718d74a17a75`, and bundled Dart `3.14.2` in
[`flutter-sdk.json`](../../apps/dashboard/tool/flutter-sdk.json). The recorded
archive and SHA-256 are for **Linux x64**. They do not establish a Windows SDK
archive hash or a Windows build environment.

The app lockfile is
[`pubspec.lock`](../../apps/dashboard/pubspec.lock), SHA-256
`f089c36d48b748252289c9594e183c826c56592723ec942ca93d3e9a0f0585c4`, with 27
package entries. Direct package dependencies are Flutter SDK libraries and
`intl 0.20.3`; `flutter`, `flutter_localizations`, `flutter_test`, and
`sky_engine` are SDK entries represented as `0.0.0` in the lockfile. The
lockfile records package versions and hosted-package hashes, not license terms.
Its SDK constraints (`Dart >=3.13.0-0 <4.0.0`, Flutter
`>=3.18.0-18.0.pre.54`) are compatibility bounds; the version manifest is the
exact recorded pin.

`SDK-SETUP.md` records that Flutter `3.50.2`/Dart `3.14.2` was installed and
used on Linux during T03 setup. In this packaging worktree, neither `flutter`
nor `dart` is on `PATH`, and the recorded `/workspace/flutter-sdk-3.50.2`
installation directory is absent. Current Windows tooling availability is
therefore **unverified/unavailable here**. No Windows Flutter archive,
Windows SDK, Visual Studio Build Tools, CMake, or Windows packaging tool pin is
recorded in this repository.

## License and notice evidence

No tracked repository `LICENSE`, `NOTICE`, or `COPYING` file was found. The
lockfile provides a resolved dependency list but no SPDX identifiers or
license texts. No complete dependency license inventory, Flutter/Dart SDK
notice bundle, or redistribution review is present in the inspected source.
This is an evidence gap, not a conclusion that any dependency may or may not be
redistributed. Distribution remains blocked until the owner arranges review of
the exact locked package tree and SDK notices, approves any obligations, and
commits the required notices without copying proprietary material.

## Proposed Windows runner and package inputs

The candidate runner is Flutter's Windows desktop runner for x64, with a
release-mode build. The runner source under `apps/dashboard/windows/` is
hand-authored against the checked-in SDK pin's Flutter template structure at revision
`7ba05ddf9b7af365a5d690bd7c42718d74a17a75`. It is source only: no Flutter
generator, CMake configure, build, or generated plugin files were run. The
template's root CMake minimum is 3.14 and configures C++17. The exact source
revision is recorded as the compatibility reference; this compact runner keeps
the Flutter Windows host boundary and target/layout contract without vendoring
the upstream generated files.

The proposed command is:

```text
flutter build windows --release --target lib/main.dart
```

The conventional output candidate is
`build/windows/x64/runner/Release/`; it is **unverified** until an authorized
Windows build confirms the actual output.

### Windows build prerequisite matrix

| Component | Exact repository requirement / evidence | Status before first build |
|---|---|---|
| Flutter SDK | `3.50.2`, revision `7ba05ddf9b7af365a5d690bd7c42718d74a17a75`; app lock `f089c36d48b748252289c9594e183c826c56592723ec942ca93d3e9a0f0585c4`; bundled Dart `3.14.2`. | Version pinned; Windows archive hash and provenance verification still require owner-approved selection. Existing archive evidence is Linux x64 only. |
| Dart SDK | Bundled Dart `3.14.2` from the pinned Flutter SDK. | Version identified; do not install separately. |
| Visual Studio | Flutter's current Windows setup requires Visual Studio with the **Desktop development with C++** workload (`Microsoft.VisualStudio.Workload.NativeDesktop`). Visual Studio is separate from VS Code. | Workload identified. The Flutter setup guide says install/update the latest Visual Studio and gives no version pin; an exact Visual Studio/Build Tools release and component manifest need owner approval before the reproducible build. |
| CMake | Flutter Windows runner template declares `cmake_minimum_required(VERSION 3.14)` and uses C++17. | Minimum identified; exact CMake release is not constrained by the repository or Flutter setup guide. Select and pin an approved version before building. |
| Windows SDK | Required by the MSVC Windows desktop runner; Flutter's setup guide does not pin an SDK version. | Exact Windows SDK version is unresolved and needs owner approval. |
| Target architecture/configuration | x64, Release. | Recorded as proposal; package identity, artifact path, and build remain unverified until an authorized Windows build. |

Official references (reviewed 2026-12-06): [Flutter Windows setup](https://docs.flutter.dev/platform-integration/windows/setup), [Flutter Windows build and distribution](https://docs.flutter.dev/platform-integration/windows/building), [Flutter SDK archive](https://docs.flutter.dev/install/archive), and the pinned Flutter Windows template files at [revision `7ba05dd`](https://github.com/flutter/flutter/tree/7ba05ddf9b7af365a5d690bd7c42718d74a17a75/packages/flutter_tools/templates/app/windows.tmpl).

These component requirements are build prerequisites. Installer selection,
signing identity and secret handling, legal review and notices, production
service configuration, and deployment authorization are separate release
prerequisites; they do not determine whether the source can compile.

### Blocker classification and owner decisions

| Gate | What blocks it | Owner decision or evidence needed |
|---|---|---|
| First reproducible Windows build | No reviewed Windows Flutter archive hash/provenance; no exact Visual Studio release/component manifest, Windows SDK version, or CMake release is pinned. | Approve and record those toolchain inputs in the manifest. Authorize the first Windows build separately; the CMake-generated and Flutter-ephemeral outputs are not present. |
| Installer construction | No distribution format, package identity/publisher, display name/version mapping, install scope, or upgrade/uninstall policy is selected. | Select the format and approve identity plus install lifecycle behavior. This is not needed to compile the desktop runner. |
| Signed external distribution | No signing identity, certificate secret reference/provider, timestamp service, or signature policy. | Select an owner-controlled signing approach and secret storage. This blocks signed release distribution, not source compilation. |
| Redistribution/legal release | The 27-entry pub lock and exact Flutter/Dart SDK notices do not have a completed legal review, verified SPDX/SBOM, or committed required notices. | Assign legal/release reviewer; resolve unknown/conflicting licenses and required attributions. This blocks redistribution, not source compilation. |
| Production operation/deployment | The Windows `main.dart` composition remains explicitly unconfigured/fail-closed; production identity/session, service endpoint, deployment target, and operational controls remain unresolved. | Approve production composition, identity, environment and deployment controls. A build alone does not establish deployment readiness. |

No installer, signing, license, or production deployment choice is implied by
the runner source or build matrix.

MSIX is recorded as a candidate installer format, not a decision. ZIP and MSI
remain alternatives pending distribution and installation requirements. The
package identity, publisher, display name, package version mapping from the
current `pubspec.yaml` version `0.1.0+1`, install scope, and upgrade/uninstall
behavior are unset. No publisher identity or certificate subject has been
invented.

Release signing is a proposed requirement. The certificate subject/thumbprint,
owner-controlled certificate secret reference, timestamp service, signing
provider, and signing policy are all unset. A release package must not be
produced as if it were signed until those values are supplied through the
owner's approved secret mechanism and the signature is verified in an
authorized Windows environment. Credentials and environment files must never
be included in the app package.

## Owner-resolved release prerequisites

- Provide the production dashboard composition and endpoint/session
  configuration. The current `main.dart` deliberately uses an unconfigured,
  fail-closed gateway and displays the localized unavailable state; a Windows
  build from that entry point is not a usable production dashboard.
- Approve and record the Windows Flutter SDK archive hash, Visual Studio
  release/components, exact CMake release, and Windows SDK version. Flutter's
  published setup currently names the C++ workload, but does not provide
  pinned versions for the latter three toolchain components.
- Approve a Windows distribution format, product/display name, application
  identity, package version mapping, install scope, and upgrade/uninstall
  behavior.
- Provide an exact Windows Flutter archive hash and owner-approved Windows
  host toolchain pins from the prerequisite matrix above.
- Review the locked 27-entry pub dependency tree and the exact Flutter/Dart SDK
  notices; determine redistribution obligations and commit required notices.
- Select and provision the signing certificate and timestamp policy using
  owner-controlled secret storage. Do not put certificate material or private
  keys in this repository.
- Author the bounded install, upgrade, uninstall, architecture, package
  signature, and artifact-integrity specifications before any authorized
  Windows build or packaging validation.
- Obtain the owner's explicit authorization for the exact Windows build and
  packaging target. Builds, install checks, and validation remain **NOT_RUN**.

This task authored runner/build configuration and packaging specifications
only. No build, test discovery, test, lint, typecheck, benchmark, CI, or
deployment was run. The eight proposed Windows packaging specifications in the
manifest are all **NOT_RUN** and require separate owner authorization before
execution.
