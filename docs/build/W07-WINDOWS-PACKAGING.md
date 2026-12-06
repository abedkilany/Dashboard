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
release-mode build. The proposed command is:

```text
flutter build windows --release --target lib/main.dart
```

The conventional output candidate is
`build/windows/x64/runner/Release/`; it is **unverified** until an authorized
Windows build confirms the actual output. No generated `windows/` runner
project is present in the baseline. Creating and reviewing that host project,
pinning the Windows Flutter archive hash, and selecting exact Visual Studio
Build Tools, CMake, and Windows SDK versions are prerequisites; none are
selected here.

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
- Approve a Windows distribution format, product/display name, application
  identity, package version mapping, install scope, and upgrade/uninstall
  behavior.
- Provide an exact Windows Flutter archive/revision/hash and supported Windows
  host toolchain pins, including Visual Studio components, Windows SDK, and
  CMake or other selected build prerequisites.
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

This task authored packaging definitions and these specifications only. No
build, test discovery, test, lint, typecheck, benchmark, CI, or deployment was
run. The seven proposed Windows packaging specifications in the manifest are
all **NOT_RUN** and require separate owner authorization before execution.
