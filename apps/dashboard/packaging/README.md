# R02 prototype packaging

The Windows workflow builds the Flutter Windows release into one per-user MSI.
It includes the complete Flutter release directory and app-local Microsoft
Visual C++ runtime files copied from the Windows build runner. The Android
workflow creates the missing Flutter Android platform scaffold in the runner,
then builds one universal APK. Both workflows use only a Windows GitHub-hosted
runner and have `workflow_dispatch` as their only trigger.

Build-time inputs are pinned to Flutter `3.50.2` / revision
`7ba05ddf9b7af365a5d690bd7c42718d74a17a75`; its Windows archive SHA-256 is
`66e36808bef44e7eea605e13cb18e809ff6529d4fbda8bb330a0a1e6603775e8`. The
workflow downloads that archive from the official Flutter release bucket and
checks the hash before extraction. WiX CLI `5.0.2` is installed only on the
ephemeral Windows runner to author the MSI; its NuGet package declares `MS-RL`
([package metadata](https://api.nuget.org/v3-flatcontainer/wix/5.0.2/wix.nuspec)).
WiX is not included in the customer installer. Flutter and generated Android
SDK project dependencies, Flutter plugins, WiX transitive tools, and Visual
C++ runtime files still require a full dependency/license and redistribution
notice review before release.

`flutter_secure_storage` 11.2.0 requires Android API level 23 or higher. The
Android packaging workflow sets the generated Gradle `minSdk` to 23 and fails
if the pinned Flutter template already specifies a higher numeric minimum or
does not match a recognized template expression. The app storage path uses
`path_provider` to obtain the platform application-support directory; this
`path_provider` 2.1.5 plugin and all transitive/native licenses must be included
in the dependency review.

A separate manual Windows-only dependency resolution workflow (r02-resolve-dependencies.yml) produces a candidate lock and dependency graph without building or testing. It requires an owner-authored Issue #145 line `AUTHORIZE R02 dependency resolution only at <full SHA>`. Review the artifact and licenses, then commit the lock before package builds. The dependency workflow must first be registered on the default branch under the owner's merge policy; no dispatch is implied.

The manual workflows must be merged into the default branch before GitHub
offers them for dispatch. They were not dispatched as part of this mission.
Run 48958872624 generated the R02 lock successfully. The verified LF-normalized lock is committed (87 entries; SHA-256 b29bfa836b0e09caf9f8b71a7c52b4a712edc96c9318f944c3b6af5514965d63). The registered, main-only prototype workflows remain manual and exact-SHA authorized. Collect and review original license evidence before prototype package distribution; no build or test was run.

The exact Flutter inputs are `3.50.2` / revision
`7ba05ddf9b7af365a5d690bd7c42718d74a17a75`, from the official Windows archive
with the SHA-256 shown above. Android packaging runs on the GitHub-hosted
`windows-2022` image (not a Linux runner) and refuses to proceed unless that
image already contains Android API 35, Build Tools 35.0.0, and Android command
line tools. It records the runner image version and SDK tool/package inventory
in the run summary. GitHub-hosted image contents can change over time, so this
is recorded runner provenance rather than a fixed Android SDK image. The
workflow does not install tooling on an owner's device or dispatch any run.

Neither package is release-signed. The Windows MSI is unsigned, and the
Android APK uses only the generated project's default debug signing identity
if the Flutter template supplies one. No stable keystore or Windows signing
certificate is stored in the repository or Actions. These artifacts therefore
do not establish a production update identity and are not release packages.

These are prototype workflows, not release certification. There is no signing
certificate or stable Android upload key in this repository. The Windows MSI is
unsigned. The APK uses the Flutter/Android debug signing configuration when the
generated project provides it, so it is suitable for clean-device prototype
installation only and cannot serve as a production update identity. Do not
publish these artifacts as a commercial release.

The workflows require an owner-authored comment on Issue #145 with this exact
line for the target commit and platform before dispatch:

```text
AUTHORIZE R02 Windows package build and validation at <full-40-character-commit-sha>
```

or:

```text
AUTHORIZE R02 Android package build and validation at <full-40-character-commit-sha>
```

The workflow verifies the commenter, issue, platform, and exact SHA. The
dispatcher must also be the repository owner. No workflow was dispatched for
R02; builds and package validation remain `NOT_RUN`.

## Clean-device acceptance criteria

Select and publish the supported Windows and Android versions before release.
On clean devices at the minimum and current supported OS versions, later
owner-authorized acceptance must verify:

1. The single MSI or APK installs and launches without a separately installed
   Dashboard runtime, database driver, service, Python, Docker, WSL, or Linux.
2. First-run setup works fully inside Dashboard and persists non-secret local
   profile/data after a restart.
3. A configured SQL Server connection validates TLS certificates, uses a
   read-only database principal, and never includes credentials in logs or
   diagnostics. If SQL Server is unsupported on either OS, the app must say so
   and fail closed rather than simulate a connection.
4. Local SQLite data survives restart and reports write/read failures without
   treating missing values as zero.
5. The Windows package installs per-user and uninstalls cleanly. App-local CRT
   and Flutter/plugin libraries load without an extra runtime installation.
6. The Android package covers the declared ABIs and installs through the
   documented sideload flow. Update signing identity and backup behavior are
   documented before any production distribution.
7. An interrupted install/update leaves a recoverable app and does not corrupt
   the local database.
8. The package inventory, native dependencies, licenses, and notices are
   reviewed for redistribution.

These are acceptance gates, not results from this mission. The MSI/WiX path,
Windows runtime closure, Android package scaffolding, database provider,
credentials, TLS, and clean-device installation remain unverified until the
owner authorizes the appropriate exact-SHA workflow and device review.
