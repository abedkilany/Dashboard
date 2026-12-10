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
}
