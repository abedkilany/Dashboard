# R02 prototype dependency evidence

Direct-package source evidence below was reviewed before dependency resolution. Run [48958872624](https://github.com/abedkilany/Dashboard/actions/runs/48958872624) successfully generated the full lock; artifact 16609229381 SHA-256 `4811def9e6c2adc89188b2abf5826c090b7e8171c8b6dcf5a5086232bd64e78e`. The committed lock is byte-identical after CRLF to LF normalization (SHA-256 `b29bfa836b0e09caf9f8b71a7c52b4a712edc96c9318f944c3b6af5514965d63`, Git blob `68437208d844daa6a6744b573cd66caac0934c89`). 87 entries: 82 hosted and five SDK; 42 retained from prior lock and 45 added. Path is now direct. Full original-text review is pending; no production approval or target-runtime certification.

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

- Resolved `sqlite3` is 3.9.3, not the earlier 3.1.2 candidate. The exact locked source and bundled native SQLite notices must be reviewed.
- The documented direct package license types (MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0 for OpenSSL) do not identify a paid runtime license. This is not a conclusion about all 87 entries or commercial redistribution.
- Existing R21 evidence covers the previous 42 entries; the new 45 require exact original notices. Platform-specific engine, native binary, CRT, Android SDK/Gradle dependency and final payload licensing still need review. Development tooling is not installed on customer devices.
- Lock pinning is complete. License evidence collection uses the established R21 archive collector with the pinned Windows SDK, only after owner authorization; it does not build or test. Inspect its original notices and resolve any restrictive or missing terms before prototype distribution.

## Compatibility and release gate

Build, TLS/auth/query behavior, clean-device installation and native payload closure are NOT_RUN / unverified. Before distribution: generate a
complete SBOM, retain all applicable licenses/notices, configure Android
backup exclusion, document the supported OS/ABI matrix, and review release
signing and installer payloads.
