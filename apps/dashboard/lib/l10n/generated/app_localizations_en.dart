// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'Dashboard';

  @override
  String get welcomeHeading => 'Your analytics workspace';

  @override
  String get welcomeBody =>
      'Connect a data source to begin exploring your organization’s metrics.';

  @override
  String get sampleCardLabel => 'Sample records';

  @override
  String get visualizationTypeKpi => 'Key performance indicator';

  @override
  String get visualizationTypeChart => 'Chart';

  @override
  String get visualizationTypeTable => 'Table';

  @override
  String get visualizationStatusComplete => 'Complete';

  @override
  String get visualizationStatusPartial => 'Partial results';

  @override
  String get visualizationStatusUnavailable => 'Data unavailable';

  @override
  String get visualizationStateValue => 'Available';

  @override
  String get visualizationStateMissing => 'Missing';

  @override
  String get visualizationStateNull => 'No value';

  @override
  String get visualizationStateInvalid => 'Invalid value';

  @override
  String get visualizationStateStale => 'Stale';

  @override
  String get visualizationStateUnavailable => 'Unavailable';

  @override
  String get visualizationStateUnsupported => 'Unsupported';

  @override
  String get dashboardAccessibilityFocusHint =>
      'Press Tab to focus this visualization. Its contents remain available to screen readers.';

  @override
  String get dashboardUnknownLabel => 'Dashboard visualization';

  @override
  String get dashboardSampleNotice =>
      'Synthetic sample data. No live source is connected.';

  @override
  String get dashboardFilterHeading => 'Filter this dashboard';

  @override
  String get dashboardRegion => 'Region';

  @override
  String get dashboardAllRegions => 'All regions';

  @override
  String get dashboardNorth => 'North';

  @override
  String get dashboardSouth => 'South';

  @override
  String get dashboardApplyFilter => 'Apply filter';

  @override
  String get dashboardExportPage => 'Request current page export';

  @override
  String get dashboardOrders => 'Orders';

  @override
  String get dashboardAverageOrder => 'Average order value';

  @override
  String get dashboardOrdersTrend => 'Order trend';

  @override
  String get dashboardMonth => 'Month';

  @override
  String get dashboardJanuary => 'January';

  @override
  String get dashboardFebruary => 'February';

  @override
  String get dashboardMarch => 'March';

  @override
  String get dashboardOrdersByRegion => 'Orders by region';

  @override
  String get connectionSetupHeading => 'Connect to your dashboard service';

  @override
  String get connectionSetupBody =>
      'The service origin is shown below. Dashboard data stays unavailable until a trusted sign-in provider is configured.';

  @override
  String get connectionServerOrigin => 'Dashboard service origin';

  @override
  String get connectionOriginMissing =>
      'No service origin is configured. Set DASHBOARD_API_ORIGIN to the HTTP or HTTPS origin provided by your administrator.';

  @override
  String get connectionSessionMissing =>
      'Authenticated sign-in is not configured for this application. Contact your administrator to complete sign-in setup.';

  @override
  String get connectionOpenDashboard => 'Open dashboard';

  @override
  String get sessionTokenLabel => 'Pilot sign-in token';

  @override
  String get sessionTokenHint => 'Enter a short-lived token provided by your administrator.';

  @override
  String get sessionSignIn => 'Sign in';

  @override
  String get sessionSignOut => 'Sign out';

  @override
  String get sessionSignInDenied => 'Sign-in was denied or the session could not be established.';

  @override
  String get sessionOriginInvalid => 'Use HTTPS for remote services. HTTP is allowed only for loopback.';

  @override
  String get runtimeWorkspace => 'Runtime setup';
  @override
  String get runtimeSourceId => 'Source ID';
  @override
  String get runtimeSourceName => 'Source name';
  @override
  String get runtimeSecretReference => 'Provisioned secret reference';
  @override
  String get runtimeSchemaName => 'Schema (optional)';
  @override
  String get runtimeObjectName => 'Object (optional)';
  @override
  String get runtimeRegisterSource => 'Register read-only PostgreSQL source';
  @override
  String get runtimeDiscoverSource => 'Discover source';
  @override
  String get runtimeReadCatalog => 'Refresh catalog';
  @override
  String get runtimeMappingId => 'Mapping ID';
  @override
  String get runtimeMappingRevision => 'Mapping revision';
  @override
  String get runtimeDecisionToken => 'Mapping decision token';
  @override
  String get runtimeApproveMapping => 'Approve mapping';
  @override
  String get runtimeDatasetId => 'Dataset ID';
  @override
  String get runtimeStartSync => 'Start sync';
  @override
  String get runtimeSyncId => 'Sync ID';
  @override
  String get runtimeCheckSync => 'Check sync status';
  @override
  String get runtimeManagementOutput => 'Latest server response';
  @override
  String get runtimeOperationFailed => 'The operation failed or is unavailable. Check the details and try again.';
  @override
  String get runtimeModelId => 'Semantic model ID';
  @override
  String get runtimeModelJson => 'Semantic model JSON';
  @override
  String get runtimeSaveModel => 'Save semantic model';
  @override
  String get runtimeKpiId => 'KPI ID';
  @override
  String get runtimeKpiVersion => 'KPI version';
  @override
  String get runtimeKpiJson => 'KPI definition JSON';
  @override
  String get runtimeSaveKpi => 'Save KPI definition';
  @override
  String get runtimeDashboardId => 'Dashboard ID';
  @override
  String get runtimeDashboardLayoutJson => 'Dashboard layout JSON';
  @override
  String get runtimeExpectedRevision => 'Expected dashboard revision (blank for new dashboard)';
  @override
  String get runtimeSaveDashboard => 'Save dashboard layout';
  @override
  String get runtimeViewResults => 'Return to dashboard results';
  @override
  String get runtimeSourceRevision => 'Source revision';
  @override
  String get runtimeObjectId => 'Catalog object ID';
  @override
  String get runtimeFieldId => 'Catalog field ID';
  @override
  String get runtimeSchemaFingerprint => 'Schema fingerprint';
  @override
  String get runtimeTargetId => 'Semantic target ID';
  @override
  String get runtimeRequestId => 'Mapping request ID';
  @override
  String get runtimeCreateMappingDraft => 'Prepare mapping draft';
  @override
  String get runtimeCatalogPageToken => 'Catalog continuation token (optional)';

  @override
  String get dashboardLoadUnavailable => 'Dashboard is unavailable right now.';

  @override
  String get dashboardFilterApplied => 'Dashboard filter applied.';

  @override
  String get dashboardInteractionUnavailable => 'Unable to apply that filter.';

  @override
  String get dashboardExportRequested =>
      'Export request sent for the current page.';

  @override
  String get dashboardExportUnavailable => 'Unable to request this export.';

  @override
  String get dashboardYes => 'Yes';

  @override
  String get dashboardNo => 'No';

  @override
  String get localWorkspaceNameLabel => 'Workspace name';

  @override
  String get localSaveWorkspace => 'Save locally';

  @override
  String get localConfigureConnection => 'Configure a database connection';

  @override
  String get localWorkspaceSaved => 'Workspace name saved on this device.';

  @override
  String get localWorkspaceNameInvalid =>
      'Enter a workspace name with 1 to 80 characters.';

  @override
  String get localStorageUnavailable => 'Local data could not be opened or saved.';

  @override
  String get localStorageNote =>
      'Workspace preferences and synthetic records are stored on this device.';

  @override
  String get localSyntheticTotalsHeading => 'Synthetic totals by region';

  @override
  String get localRetry => 'Retry';

  @override
  String get sqlServerSetupHeading => 'Connect to Microsoft SQL Server';
  @override
  String get sqlServerConnectionBody => 'Connection settings are saved on this device. Passwords use the platform credential store. Use a read-only database account.';
  @override
  String get sqlServerAdvancedSettings => 'Advanced security settings';
  @override
  String get sqlServerTlsRequired => 'Encryption is always required. Certificate validation is enabled by default.';
  @override
  String get sqlServerCertificateHostName => 'Expected certificate host name (optional)';
  @override
  String get sqlServerConnectTimeout => 'Connection timeout (seconds)';
  @override
  String get sqlServerTimeoutRange => 'Enter a timeout from 1 to 60 seconds.';
  @override
  String get sqlServerCustomCaUnavailable => 'Custom certificate authority import is not available yet. Use a certificate trusted by this device.';
  @override
  String get sqlServerForgetConfirmationTitle => 'Forget this connection?';
  @override
  String get sqlServerForgetConfirmationBody => 'This removes the saved connection and its password from this device.';
  @override
  String get localCancel => 'Cancel';
  @override
  String get sqlServerCustomCaAvailableNote => "On Windows, imported CA certificates are stored in this app's private data and trusted for this connection only after confirmation.";
  @override
  String get sqlServerImportCertificate => 'Import trusted CA certificate (PEM)';
  @override
  String get sqlServerTrustCertificateTitle => 'Trust this certificate authority?';
  @override
  String get sqlServerTrustCertificateBody => 'Review the certificate identity and connection scope below. Trusting it allows this certificate authority to validate the server certificate for this connection. Confirm before the password is sent.';
  @override
  String get sqlServerTrustCertificateConfirm => 'Trust for this connection';
  @override
  String get sqlServerPemFileType => 'PEM certificate';

  @override
  String get sqlServerCertificateTrustUnavailable => 'The selected CA certificate is missing, invalid, expired, or does not match this connection. Import a valid CA or reset the certificate selection. [DB-CA]';

  @override
  String get sqlServerCertificateConsentRequired => 'Confirm trust for this connection and re-enter the password. [DB-CA-CONSENT]';

  @override
  String get sqlServerResetCertificate => 'Remove selected CA';

  @override
  String get sqlServerCertificateResetNote => 'CA selection cleared for this draft. Enter the password and test to save the change; the saved connection is unchanged until verification succeeds.';

  @override
  String get sqlServerCertificateImportFailed => 'The certificate could not be validated or imported. Choose a valid, unexpired PEM CA certificate.';
  @override
  String get sqlServerProfileName => 'Connection name';
  @override
  String get sqlServerHost => 'Server host';
  @override
  String get sqlServerPort => 'Port';
  @override
  String get sqlServerDatabase => 'Database';
  @override
  String get sqlServerUsername => 'Username';
  @override
  String get sqlServerPassword => 'Password';
  @override
  String get sqlServerSaveConnect => 'Test and save connection';
  @override
  String get sqlServerTestPassed => 'Encrypted connection verified. Certificate validation is enabled.';
  @override
  String get sqlServerTestFailed => 'Connection could not be verified. Check the settings, network access, and certificate.';
  @override
  String get sqlServerDiscoverTables => 'Discover tables';
  @override
  String get sqlServerSelectTable => 'Table';
  @override
  String get sqlServerSelectColumns => 'Columns to preview';
  @override
  String get sqlServerReadPreview => 'Read up to 100 rows';
  @override
  String get sqlServerNoTables => 'No tables are available to this account.';
  @override
  String get sqlServerPreviewLimit => 'Preview is capped at 100 rows and 16 columns and uses a read-only SELECT.';
  @override
  String get sqlServerSavedProfiles => 'Saved connections';
  @override
  String get sqlServerDeleteProfile => 'Forget connection';
  @override
  String get sqlServerProfileDeleted => 'Connection and saved password removed.';
  @override
  String get sqlServerNetworkFailed => 'Network connection failed. Check the server address, TCP port and firewall. [DB-NETWORK]';

  @override
  String get sqlServerConnectionTimeout => 'Connection timed out. Check that SQL Server is reachable and listening on the configured port. [DB-TIMEOUT]';

  @override
  String get sqlServerTlsFailed => 'Secure connection failed. Check the server TLS certificate, trusted certificate authority and matching server name. [DB-TLS]';

  @override
  String get sqlServerNativeTlsUnavailable => 'The bundled SQL Server TLS component could not be loaded. Contact application support. [DB-TLS-RUNTIME]';

  @override
  String get sqlServerLoginRejected => 'SQL Server rejected the login. Check the username, password and SQL authentication settings. [DB-LOGIN]';

  @override
  String get sqlServerDatabaseUnavailable => 'SQL Server could not open the requested database. Check its name, availability and account access. [DB-DATABASE]';

  @override
  String get sqlServerPermissionDenied => 'SQL Server denied the required read access. Ask the database administrator to review the read-only account permissions. [DB-PERMISSION]';

  @override
  String get sqlServerQueryTimeout => 'The verification query timed out. The connection opened, but the read-only check did not finish in time. [DB-QUERY-TIMEOUT]';

  @override
  String get sqlServerQueryFailed => 'The connection opened, but the read-only verification query failed. [DB-QUERY]';

  @override
  String get sqlServerConnectionCheckFailed => 'The verification query returned an unexpected result. Contact application support. [DB-PROBE]';

  @override
  String get sqlServerCredentialUnavailable => 'The local secure credential store could not be accessed. [DB-CREDENTIAL]';

  @override
  String get sqlServerProfileSaveFailed => 'SQL Server verification succeeded, but the local connection profile could not be saved. [DB-SAVE]';

  @override
  String get sqlServerPasswordNeeded => 'Enter a password or select a saved connection with stored credentials.';
  @override
  String get sqlServerTableLoadFailed => 'Table discovery failed or is unavailable.';
  @override
  String get sqlServerPreviewLoadFailed => 'The bounded table preview could not be loaded.';
  @override
  String get sqlServerCompatibilityMode => 'Trust server certificate (compatibility mode)';
  @override
  String get sqlServerCompatibilitySubtitle => 'Only for a known server with an untrusted certificate. Encryption remains on.';
  @override
  String get sqlServerCompatibilityTitle => 'Connect without verifying server identity?';
  @override
  String get sqlServerCompatibilityWarning => 'The connection is encrypted, but the server identity will not be verified. An impersonated server could receive your credentials or data. Use only for an explicitly trusted endpoint; prefer a validated certificate.';
  @override
  String get sqlServerCompatibilityConfirm => 'Accept risk and connect';
  @override
  String get sqlServerCompatibilityConnected => 'Connected with encryption; server identity is NOT verified.';
  @override
  String get sqlServerInitialDatabase => 'Initial database (default: master)';
  @override
  String get sqlServerAvailableDatabases => 'Available databases';
  @override
  String get sqlServerChooseDatabases => 'Choose databases';
  @override
  String get sqlServerApplyDatabases => 'Apply selection';
  @override
  String get sqlServerActiveDatabase => 'Browse selected database';
  @override
  String get sqlServerRefreshDatabases => 'Refresh databases';
  @override
  String get sqlServerCatalogLoadFailed => 'Database discovery failed. [DB-CATALOG]';
  @override
  String get sqlServerCatalogLimitExceeded => 'Catalog exceeds the supported discovery limit. No partial inventory was accepted. [DB-CATALOG-LIMIT]';
}
