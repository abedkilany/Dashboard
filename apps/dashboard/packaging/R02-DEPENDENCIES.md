# R02 prototype dependency evidence

Reviewed against the pinned R02 branch before dependency resolution. The exact
direct pins below are in `apps/dashboard/pubspec.yaml`; they are **not yet in
`pubspec.lock`**. No package resolution, tests, build, or Actions run was
performed for this inventory. Archive digests are SHA-256 values published by
pub.dev and independently recomputed for the downloaded archives where noted.
This is source review, not target-runtime compatibility certification.

## Windows and Android dependency matrix

| Package / pin | Archive SHA-256 | Platform and SDK evidence | License evidence / redistribution notes |
|---|---|---|---|
| `mssql_driver_with_native_tls` 0.5.12 | `de4e43b3bab25bcc24f82faf477e82667dffc7bcc8fc5f29b8e76631e26cbcc4` | pubspec marks Windows and Android; SDK `>=3.13.0`. Its published `hook/build.dart` maps Windows x64 and Android armv7, arm64, and x86_64 native TLS helpers. It does not map Windows ARM64 or Android x86. The exact v0.5.12 release zips exist; extracted DLL/SO SHA-256 values match the package's in-source pin table. The Dart package implements TDS 7.4; its docs say TDS 8.0 strict encryption is unsupported. | Package `LICENSE`: MIT. `THIRD_PARTY_NOTICES.md`: OpenSSL 3.5.7 on Android and OpenSSL from vcpkg on Windows, Apache-2.0. Native helper is fetched at app build time from the package-pinned GitHub release when no cached helper exists and bundled as a code asset. This is not a separately installed customer driver. Exact app bundle/signature behavior remains unbuilt and unverified. |
| `flutter_secure_storage` 11.2.0 | `d4e1fb6b2cb524868929e78dc0282fa000554b22060fb53789dc481c9fc95bb8` | Plugin metadata declares Android and Windows; SDK `>=3.8.0`, Flutter `>=3.19.0`. Android min API is 23 per package README. Windows uses the federated `flutter_secure_storage_windows` plugin. | Archive `LICENSE`: BSD-3-Clause. README documents default Android RSA-OAEP/AES-GCM storage and requires Android backup disabled or secure-storage files excluded. Windows federated plugin version 4.2.2 archive digest `471951813a97006d899db4948acc654a4f28c440083ea08178935ce20b173ec1`; its README describes AES-GCM files with the key stored through Windows Credential Manager; archive license is BSD-3-Clause. The Windows plugin README lists ATL libraries as a development toolchain requirement; this is not evidence that the customer needs separate software. |
| `sqflite` 2.4.7 | `311c7c29259ff1e8b7f56c5a4bce7095360d28b8a70e16a6c5bb2a3909ad51d7` | Android plugin (the published package also targets iOS/macOS); SDK `^3.12.0`, Flutter `>=3.44.0`. This app selects the Android platform database implementation. | Archive `LICENSE`: BSD-2-Clause. Uses Android's platform SQLite; no separate driver is required on the customer device. |
| `sqflite_common_ffi` 2.4.8 | `6cab7807a0fc5b254ed294477bed122c726cb006ad80a5f726bc9dda6e4f7d9d` | README explicitly supports Windows/Android and says release 2.4.0+ uses `sqlite3` 3.x with build hooks to bundle SQLite on Windows and Android. SDK `^3.12.0`. | Archive `LICENSE`: BSD-2-Clause. Its native SQLite dependency and all transitive/native licenses must be captured from a generated lock/SBOM before distribution. |
| `path` 1.9.1 | `75cca69d1490965be98c73ceaea117e8a04dd21217b37b292c9ddbec0d955bc5` | SDK `^3.4.0`; pure Dart path utilities, no platform runtime. | Archive `LICENSE`: BSD-3-Clause. |
| `path_provider` 2.1.5 | `50c5dd5b6e1aaf6fb3a78b33f6aa3afca52bf903a8a5298f53101fdaee55bbcd` | README supports Android SDK 16+ and Windows 10+; SDK `^3.4.0`, Flutter `>=3.22.0`. Used to locate user-writable app data for the SQLite database. | Archive `LICENSE`: BSD-3-Clause. Federated platform packages and their exact resolved versions remain subject to lock/SBOM review. |

## Transitive/native inventory status

- `sqflite_common_ffi` declares `sqlite3 >=3.1.2 <5.0.0`; the source README says version 3 bundles SQLite through native build hooks. Pub.dev currently lists `sqlite3` 3.1.2 (archive SHA-256 `1d2d2afee96acccabf315e169a4d28019fa21d5217ee014840058a7fbc2008c6`), with Windows and Android platform metadata and SDK `>=3.9.999`. That is a candidate source record, **not the resolved application version**, because the R02 lockfile has not been generated.
- `mssql_driver_with_native_tls` has compatible dependencies in its published manifest, but its complete resolved Dart/native dependency closure is not known until the app lockfile is generated. The driver archive itself is MIT and explicitly lists OpenSSL's Apache-2.0 notice. Recheck all assets/native notices included in the final installer.
- `flutter_secure_storage` uses platform subpackages, including `flutter_secure_storage_windows`; the exact resolved versions and all platform-interface/transitive notices are not locked yet.
- Existing manifest dependencies include `file_selector: 1.1.0` and `intl: any`; the latter is not an exact direct version in the manifest. Reconcile the full direct/transitive dependency closure and all redistribution notices after package resolution.
- Windows release builds need the normal Flutter/Visual C++ build toolchain on the Windows runner. Android release packaging needs the Android SDK/NDK tooling on the runner. These are build-time tools, not customer runtime prerequisites. R02's manual workflows target Windows runners only; no workflow was run.

## Compatibility and release gate

This evidence supports a plausible build configuration for Windows x64 and
Android armv7/arm64/x86_64. It does not establish that the application builds,
that TLS/auth/query behavior works against customer SQL Server versions, or
that the packages install cleanly on supported devices. Those claims remain
unverified until owner-authorized exact-SHA package workflows and clean-device
checks. Before distribution: resolve and commit the app lockfile, generate a
complete SBOM, retain all applicable licenses/notices, configure Android
backup exclusion, document the supported OS/ABI matrix, and review release
signing and installer payloads.
