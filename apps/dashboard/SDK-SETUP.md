# Flutter SDK baseline

The T03 baseline was pinned to the latest official stable Flutter release at
provisioning: Flutter `3.50.2`, framework revision
`7ba05ddf9b7af365a5d690bd7c42718d74a17a75`, bundled Dart `3.14.2`, Linux
x64. The exact version, revision, official archive URL, and SHA-256 are recorded
in [`tool/flutter-sdk.json`](tool/flutter-sdk.json). The official Flutter
release metadata was checked on 2026-12-05. Do not resolve a floating stable
channel, use a mirror, or install a different version for this baseline.

The official Linux x64 archive
`flutter_linux_3.50.2-stable.tar.xz` was downloaded from Flutter's Google Cloud
release storage. Its SHA-256 was verified as
`7a625ddf6a3370342e36e9a8b81092150f02455457ba81a17286e1ad0fd71462` before
extracting into the isolated user-owned directory
`/workspace/flutter-sdk-3.50.2`. The installed SDK reported Flutter 3.50.2,
revision `7ba05ddf9b`, and Dart 3.14.2. The archive is not checked into the
repository. The tool-version output was:

```text
Flutter 3.50.2 • channel stable • https://github.com/flutter/flutter.git
Framework • revision 7ba05ddf9b (6 hours ago) • 2026-12-04 15:16:04 -0800
Engine • hash 30b324ad2b91dcbebcffcb12b29235730e06170e (revision 243fd89367) (2 days ago) • 2026-12-02 22:13:26.000Z
Tools • Dart 3.14.2 • DevTools 2.61.0
```

## Package and localization setup

With the pinned SDK on `PATH`, resolve the app dependencies from this directory
using:

```sh
cd apps/dashboard
flutter pub get
```

`flutter pub get` completed successfully on 2026-12-05 and generated the
committed `pubspec.lock` for Flutter 3.50.2/Dart 3.14.2. It resolved the
current constraints and reported two packages with newer versions that are
incompatible with those constraints; no upgrades were selected. Generate
localization resources from the checked-in ARB source using:

```sh
flutter gen-l10n
```

`flutter gen-l10n` completed successfully on 2026-12-05 and generated
`lib/l10n/generated/app_localizations.dart` and
`lib/l10n/generated/app_localizations_en.dart`. The no-op deprecated
`synthetic-package` setting was removed from `l10n.yaml` after `flutter pub
get` reported it had no effect. These commands provision dependencies and
generated source only; they do not run tests, builds, doctor, lint, typecheck,
or other validation. Test execution continues to require the owner's separate
personal authorization for an exact scope and revision. No SDK upgrade is
included; future upgrades follow
[`SDK-POLICY.md`](../../docs/SDK-POLICY.md) in an isolated reviewed change.

T03 execution inventory: `flutter --version` (tool version output only),
`flutter pub get`, and `flutter gen-l10n` were run with this pinned SDK. Tests,
builds, doctor, lint, typecheck, test discovery, validation, benchmarks, and CI
were **not run**.
