# R02-PROBE-01: isolated Microsoft SqlClient proof

This standalone Windows x64 WinForms utility tests one SQL Server connection using the official `Microsoft.Data.SqlClient` provider. It is isolated under `tools/sqlclient-probe`; it does not alter the Dashboard application or its installer.

## Pinned source versions

- .NET SDK `10.0.405`; .NET `10.0.16` self-contained runtime. .NET 10 is an active LTS channel with support through 2028-11-14. The official release metadata listed these versions on 2026-12-08. `global.json` disables SDK roll-forward.
- `Microsoft.Data.SqlClient` `8.0.0`, stable release dated 2026-11-26. Its NuGet package contains a `net10.0` asset. Its provider XML documents `Mandatory` and `Optional` encryption modes and the `HostNameInCertificate` property. No expected-certificate-name field is exposed in this prototype.
- The package declares MIT licensing. Native Windows x64 SNI dependency is `Microsoft.Data.SqlClient.SNI.runtime` `8.0.0`, selected by SqlClient's dependency range; its package contains `runtimes/win-x64/native/Microsoft.Data.SqlClient.SNI.dll`.

These versions and support statements are source metadata, not build or runtime evidence. A generated `packages.lock.json` is not included: this environment has no .NET SDK, and installing one or running restore/build was outside the assignment. Do not treat this source as package-locked or as a compiled candidate until the lock is generated on an approved .NET 10.0.405 environment and reviewed.

## Behavior and safety limits

- One form collects host, port, database, SQL username, masked password, bounded connection timeout, encryption choice, and an optional advanced expected certificate name. There is no profile/password persistence, command-line input, logging, clipboard handling, telemetry, schema discovery, or arbitrary SQL.
- `Required` is the default and sets `Encrypt=Mandatory` and `TrustServerCertificate=false`. The certificate must validate against the connection host.
- SqlClient 8.0.0 documents `HostNameInCertificate` as the certificate name checked in place of the data source name without changing the connection destination. When supplied, the prototype applies it only in Required mode; it does not disable chain validation. It is blank by default.
- `Optional` sets `Encrypt=Optional` and `TrustServerCertificate=false`. It is limited to loopback hosts (`localhost` or a loopback IP) and asks for confirmation before sending credentials. Use only with a synthetic, non-production local endpoint and synthetic credentials/data. Application data might not be encrypted. The utility does not retry with weaker encryption.
- The only command is the constant `SELECT CAST(1 AS int)`. It has a five-second command timeout. Connection timeout is user-selected from 5 through 60 seconds. Pooling is disabled. The connection and command are disposed, and the connection is closed after the probe.
- Result display uses fixed diagnostic codes for recognized login, timeout, socket, and TLS certificate cases. Unknown errors remain `UNKNOWN`; raw provider/OS messages are never displayed or logged. It reports the encryption mode requested, not the negotiated transport state.
- The password field is cleared when the window closes. Use a least-privileged, read-only SQL account.

## Evidence sources checked

Checked 2026-12-15 UTC:

- [.NET 10 release metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json) and [.NET support policy](https://learn.microsoft.com/dotnet/core/releases-and-support)
- [Microsoft.Data.SqlClient 8.0.0 release](https://github.com/dotnet/SqlClient/releases/tag/v8.0.0), [NuGet package metadata](https://www.nuget.org/packages/Microsoft.Data.SqlClient/8.0.0), and [provider XML documentation in the package](https://api.nuget.org/v3-flatcontainer/microsoft.data.sqlclient/8.0.0/microsoft.data.sqlclient.8.0.0.nupkg)
- [Encryption and certificate validation](https://learn.microsoft.com/sql/connect/ado-net/encryption-and-certificate-validation) and [.NET deployment modes](https://learn.microsoft.com/dotnet/core/deploying/)
- [GitHub Advisory Database query for Microsoft.Data.SqlClient](https://api.github.com/advisories?ecosystem=nuget&affects=microsoft.data.sqlclient): the listed CVE-2024-0056 vulnerable ranges end below 5.1.3, and CVE-2022-41064 ranges end below 2.1.2. Neither lists 8.0.0 as affected. This was a point-in-time lookup, not a continuous vulnerability monitor.

## Windows package preparation

After source review, generate the dependency lock using the pinned SDK in a Windows environment with NuGet access:

```powershell
cd tools/sqlclient-probe/SqlClientProbe
dotnet restore .\SqlClientProbe.csproj --use-lock-file
```

Review and commit the generated `packages.lock.json` and complete third-party license inventory before packaging. The self-contained folder publish command for a separately authorized build is:

```powershell
dotnet publish .\SqlClientProbe.csproj --configuration Release --runtime win-x64 --self-contained true --no-restore --output .\artifacts\win-x64
Compress-Archive -Path .\artifacts\win-x64\* -DestinationPath .\artifacts\sqlclient-probe-win-x64.zip -Force
```

The folder package should contain `SqlClientProbe.exe`, the .NET runtime, managed provider files, native `Microsoft.Data.SqlClient.SNI.dll`, and the third-party notice. Do not distribute or claim this package is verified until a separate authorized build and isolated synthetic-endpoint trial are completed.

## Validation status

Not built, restored, published, run, linted, or tested. No SQL Server was configured or contacted. See [TEST-PLAN.md](TEST-PLAN.md) for the authored fixture plan. Candidate source commit is recorded in the delivery report after commit.
