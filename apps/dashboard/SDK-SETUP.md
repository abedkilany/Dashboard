# Flutter SDK baseline

The initial baseline is Flutter 3.50.1 stable, framework revision
`ae9b586f34a8443573f82ef57c3bf914a908cbf7`, with bundled Dart 3.14.0 on
Linux x64. The version and revision are pinned in `tool/flutter-sdk.json`.
Flutter's official archive documents the stable channel and its release
metadata; the 3.50.1 changelog and official Flutter release tracker identify
the patch release and bundled Dart line.

Provisioning is blocked in this workspace: Flutter is not installed, and a
direct read of Flutter's official release metadata endpoint
(`https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json`)
returned HTTP 403. The official SDK archive has not been downloaded. Do not
substitute mirrors or alternate release sources. On an authorized host with
official archive access, download the Linux x64 Flutter 3.50.1 archive from
the Flutter SDK archive, verify the archive's official provenance, extract it
to an isolated SDK directory, and add that pinned SDK's `bin` directory to
`PATH`. Then run `flutter pub get` in this app to create the committed
`pubspec.lock`; do not follow the floating stable channel. This fallback does
not claim that the baseline has been provisioned or validated.

No build, tests, generator, package resolution, doctor, lint, typecheck, or
other validation has been run. A localization accessor source is checked in
with its ARB template; the Flutter localization generator has not been run.
Regenerate and inspect the output using `flutter gen-l10n` after provisioning.
