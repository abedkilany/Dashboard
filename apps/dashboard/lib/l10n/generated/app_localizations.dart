import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_ar.dart';
import 'app_localizations_en.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'generated/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
      : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegates.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
    delegate,
    ...GlobalMaterialLocalizations.delegates,
  ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('ar')
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'Dashboard'**
  String get appTitle;

  /// No description provided for @welcomeHeading.
  ///
  /// In en, this message translates to:
  /// **'Your analytics workspace'**
  String get welcomeHeading;

  /// No description provided for @welcomeBody.
  ///
  /// In en, this message translates to:
  /// **'Connect a data source to begin exploring your organization’s metrics.'**
  String get welcomeBody;

  /// No description provided for @sampleCardLabel.
  ///
  /// In en, this message translates to:
  /// **'Sample records'**
  String get sampleCardLabel;

  /// No description provided for @visualizationTypeKpi.
  ///
  /// In en, this message translates to:
  /// **'Key performance indicator'**
  String get visualizationTypeKpi;

  /// No description provided for @visualizationTypeChart.
  ///
  /// In en, this message translates to:
  /// **'Chart'**
  String get visualizationTypeChart;

  /// No description provided for @visualizationTypeTable.
  ///
  /// In en, this message translates to:
  /// **'Table'**
  String get visualizationTypeTable;

  /// No description provided for @visualizationStatusComplete.
  ///
  /// In en, this message translates to:
  /// **'Complete'**
  String get visualizationStatusComplete;

  /// No description provided for @visualizationStatusPartial.
  ///
  /// In en, this message translates to:
  /// **'Partial results'**
  String get visualizationStatusPartial;

  /// No description provided for @visualizationStatusUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Data unavailable'**
  String get visualizationStatusUnavailable;

  /// No description provided for @visualizationStateValue.
  ///
  /// In en, this message translates to:
  /// **'Available'**
  String get visualizationStateValue;

  /// No description provided for @visualizationStateMissing.
  ///
  /// In en, this message translates to:
  /// **'Missing'**
  String get visualizationStateMissing;

  /// No description provided for @visualizationStateNull.
  ///
  /// In en, this message translates to:
  /// **'No value'**
  String get visualizationStateNull;

  /// No description provided for @visualizationStateInvalid.
  ///
  /// In en, this message translates to:
  /// **'Invalid value'**
  String get visualizationStateInvalid;

  /// No description provided for @visualizationStateStale.
  ///
  /// In en, this message translates to:
  /// **'Stale'**
  String get visualizationStateStale;

  /// No description provided for @visualizationStateUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Unavailable'**
  String get visualizationStateUnavailable;

  /// No description provided for @visualizationStateUnsupported.
  ///
  /// In en, this message translates to:
  /// **'Unsupported'**
  String get visualizationStateUnsupported;

  /// No description provided for @dashboardAccessibilityFocusHint.
  ///
  /// In en, this message translates to:
  /// **'Press Tab to focus this visualization. Its contents remain available to screen readers.'**
  String get dashboardAccessibilityFocusHint;

  /// No description provided for @dashboardUnknownLabel.
  ///
  /// In en, this message translates to:
  /// **'Dashboard visualization'**
  String get dashboardUnknownLabel;

  /// No description provided for @dashboardSampleNotice.
  ///
  /// In en, this message translates to:
  /// **'Synthetic sample data. No live source is connected.'**
  String get dashboardSampleNotice;

  /// No description provided for @dashboardFilterHeading.
  ///
  /// In en, this message translates to:
  /// **'Filter this dashboard'**
  String get dashboardFilterHeading;

  /// No description provided for @dashboardRegion.
  ///
  /// In en, this message translates to:
  /// **'Region'**
  String get dashboardRegion;

  /// No description provided for @dashboardAllRegions.
  ///
  /// In en, this message translates to:
  /// **'All regions'**
  String get dashboardAllRegions;

  /// No description provided for @dashboardNorth.
  ///
  /// In en, this message translates to:
  /// **'North'**
  String get dashboardNorth;

  /// No description provided for @dashboardSouth.
  ///
  /// In en, this message translates to:
  /// **'South'**
  String get dashboardSouth;

  /// No description provided for @dashboardApplyFilter.
  ///
  /// In en, this message translates to:
  /// **'Apply filter'**
  String get dashboardApplyFilter;

  /// No description provided for @dashboardExportPage.
  ///
  /// In en, this message translates to:
  /// **'Request current page export'**
  String get dashboardExportPage;

  /// No description provided for @dashboardOrders.
  ///
  /// In en, this message translates to:
  /// **'Orders'**
  String get dashboardOrders;

  /// No description provided for @dashboardAverageOrder.
  ///
  /// In en, this message translates to:
  /// **'Average order value'**
  String get dashboardAverageOrder;

  /// No description provided for @dashboardOrdersTrend.
  ///
  /// In en, this message translates to:
  /// **'Order trend'**
  String get dashboardOrdersTrend;

  /// No description provided for @dashboardMonth.
  ///
  /// In en, this message translates to:
  /// **'Month'**
  String get dashboardMonth;

  /// No description provided for @dashboardJanuary.
  ///
  /// In en, this message translates to:
  /// **'January'**
  String get dashboardJanuary;

  /// No description provided for @dashboardFebruary.
  ///
  /// In en, this message translates to:
  /// **'February'**
  String get dashboardFebruary;

  /// No description provided for @dashboardMarch.
  ///
  /// In en, this message translates to:
  /// **'March'**
  String get dashboardMarch;

  /// No description provided for @dashboardOrdersByRegion.
  ///
  /// In en, this message translates to:
  /// **'Orders by region'**
  String get dashboardOrdersByRegion;

  /// No description provided for @connectionSetupHeading.
  ///
  /// In en, this message translates to:
  /// **'Connect to your dashboard service'**
  String get connectionSetupHeading;

  /// No description provided for @connectionSetupBody.
  ///
  /// In en, this message translates to:
  /// **'The service origin is shown below. Dashboard data stays unavailable until a trusted sign-in provider is configured.'**
  String get connectionSetupBody;

  /// No description provided for @connectionServerOrigin.
  ///
  /// In en, this message translates to:
  /// **'Dashboard service origin'**
  String get connectionServerOrigin;

  /// No description provided for @connectionOriginMissing.
  ///
  /// In en, this message translates to:
  /// **'No service origin is configured. Set DASHBOARD_API_ORIGIN to the HTTP or HTTPS origin provided by your administrator.'**
  String get connectionOriginMissing;

  /// No description provided for @connectionSessionMissing.
  ///
  /// In en, this message translates to:
  /// **'Authenticated sign-in is not configured for this application. Contact your administrator to complete sign-in setup.'**
  String get connectionSessionMissing;

  /// No description provided for @connectionOpenDashboard.
  ///
  /// In en, this message translates to:
  /// **'Open dashboard'**
  String get connectionOpenDashboard;

  String get sessionTokenLabel;

  String get sessionTokenHint;

  String get sessionSignIn;

  String get sessionSignOut;

  String get sessionSignInDenied;

  String get sessionOriginInvalid;

  String get runtimeWorkspace;
  String get runtimeSourceId;
  String get runtimeSourceName;
  String get runtimeSecretReference;
  String get runtimeSchemaName;
  String get runtimeObjectName;
  String get runtimeRegisterSource;
  String get runtimeDiscoverSource;
  String get runtimeReadCatalog;
  String get runtimeMappingId;
  String get runtimeMappingRevision;
  String get runtimeDecisionToken;
  String get runtimeApproveMapping;
  String get runtimeDatasetId;
  String get runtimeStartSync;
  String get runtimeSyncId;
  String get runtimeCheckSync;
  String get runtimeManagementOutput;
  String get runtimeOperationFailed;
  String get runtimeModelId;
  String get runtimeModelJson;
  String get runtimeSaveModel;
  String get runtimeKpiId;
  String get runtimeKpiVersion;
  String get runtimeKpiJson;
  String get runtimeSaveKpi;
  String get runtimeDashboardId;
  String get runtimeDashboardLayoutJson;
  String get runtimeExpectedRevision;
  String get runtimeSaveDashboard;
  String get runtimeViewResults;
  String get runtimeSourceRevision;
  String get runtimeObjectId;
  String get runtimeFieldId;
  String get runtimeSchemaFingerprint;
  String get runtimeTargetId;
  String get runtimeRequestId;
  String get runtimeCreateMappingDraft;
  String get runtimeCatalogPageToken;

  /// No description provided for @dashboardLoadUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Dashboard is unavailable right now.'**
  String get dashboardLoadUnavailable;

  /// No description provided for @dashboardFilterApplied.
  ///
  /// In en, this message translates to:
  /// **'Dashboard filter applied.'**
  String get dashboardFilterApplied;

  /// No description provided for @dashboardInteractionUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Unable to apply that filter.'**
  String get dashboardInteractionUnavailable;

  /// No description provided for @dashboardExportRequested.
  ///
  /// In en, this message translates to:
  /// **'Export request sent for the current page.'**
  String get dashboardExportRequested;

  /// No description provided for @dashboardExportUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Unable to request this export.'**
  String get dashboardExportUnavailable;

  /// No description provided for @dashboardYes.
  ///
  /// In en, this message translates to:
  /// **'Yes'**
  String get dashboardYes;

  /// No description provided for @dashboardNo.
  ///
  /// In en, this message translates to:
  /// **'No'**
  String get dashboardNo;

  /// No description provided for @localWorkspaceNameLabel.
  ///
  /// In en, this message translates to:
  /// **'Workspace name'**
  String get localWorkspaceNameLabel;

  /// No description provided for @localSaveWorkspace.
  ///
  /// In en, this message translates to:
  /// **'Save locally'**
  String get localSaveWorkspace;

  /// No description provided for @localConfigureConnection.
  ///
  /// In en, this message translates to:
  /// **'Configure a database connection'**
  String get localConfigureConnection;

  /// No description provided for @localWorkspaceSaved.
  ///
  /// In en, this message translates to:
  /// **'Workspace name saved on this device.'**
  String get localWorkspaceSaved;

  /// No description provided for @localWorkspaceNameInvalid.
  ///
  /// In en, this message translates to:
  /// **'Enter a workspace name with 1 to 80 characters.'**
  String get localWorkspaceNameInvalid;

  /// No description provided for @localStorageUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Local data could not be opened or saved.'**
  String get localStorageUnavailable;

  /// No description provided for @localStorageNote.
  ///
  /// In en, this message translates to:
  /// **'Workspace preferences and synthetic records are stored on this device.'**
  String get localStorageNote;

  /// No description provided for @localSyntheticTotalsHeading.
  ///
  /// In en, this message translates to:
  /// **'Synthetic totals by region'**
  String get localSyntheticTotalsHeading;

  /// No description provided for @localRetry.
  ///
  /// In en, this message translates to:
  /// **'Retry'**
  String get localRetry;

  String get sqlServerSetupHeading;
  String get sqlServerConnectionBody;
  String get sqlServerCompatibilityMode;
  String get sqlServerCompatibilitySubtitle;
  String get sqlServerCompatibilityTitle;
  String get sqlServerCompatibilityWarning;
  String get sqlServerCompatibilityConfirm;
  String get sqlServerCompatibilityConnected;
  String get sqlServerInitialDatabase;
  String get sqlServerAvailableDatabases;
  String get sqlServerChooseDatabases;
  String get sqlServerApplyDatabases;
  String get sqlServerActiveDatabase;
  String get sqlServerRefreshDatabases;
  String get sqlServerCatalogLoadFailed;
  String get sqlServerCatalogLimitExceeded;
  String get sqlServerAdvancedSettings;
  String get sqlServerTlsRequired;
  String get sqlServerCertificateHostName;
  String get sqlServerConnectTimeout;
  String get sqlServerTimeoutRange;
  String get sqlServerCustomCaUnavailable;
  String get sqlServerForgetConfirmationTitle;
  String get sqlServerForgetConfirmationBody;
  String get localCancel;
  String get sqlServerCustomCaAvailableNote;
  String get sqlServerImportCertificate;
  String get sqlServerTrustCertificateTitle;
  String get sqlServerTrustCertificateBody;
  String get sqlServerTrustCertificateConfirm;
  String get sqlServerCertificateImportFailed;
  String get sqlServerPemFileType;
  String get sqlServerCertificateTrustUnavailable;
  String get sqlServerCertificateConsentRequired;
  String get sqlServerResetCertificate;
  String get sqlServerCertificateResetNote;
  String get sqlServerProfileName;
  String get sqlServerHost;
  String get sqlServerPort;
  String get sqlServerDatabase;
  String get sqlServerUsername;
  String get sqlServerPassword;
  String get sqlServerSaveConnect;
  String get sqlServerTestPassed;
  String get sqlServerTestFailed;
  String get sqlServerNetworkFailed;
  String get sqlServerConnectionTimeout;
  String get sqlServerTlsFailed;
  String get sqlServerNativeTlsUnavailable;
  String get sqlServerLoginRejected;
  String get sqlServerDatabaseUnavailable;
  String get sqlServerPermissionDenied;
  String get sqlServerQueryTimeout;
  String get sqlServerQueryFailed;
  String get sqlServerConnectionCheckFailed;
  String get sqlServerCredentialUnavailable;
  String get sqlServerProfileSaveFailed;
  String get sqlServerDiscoverTables;
  String get sqlServerSelectTable;
  String get sqlServerSelectColumns;
  String get sqlServerReadPreview;
  String get sqlServerNoTables;
  String get sqlServerPreviewLimit;
  String get sqlServerSavedProfiles;
  String get sqlServerDeleteProfile;
  String get sqlServerProfileDeleted;
  String get sqlServerPasswordNeeded;
  String get sqlServerTableLoadFailed;
  String get sqlServerPreviewLoadFailed;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['ar', 'en'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'ar':
      return AppLocalizationsAr();
    case 'en':
      return AppLocalizationsEn();
  }

  throw FlutterError(
      'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
      'an issue with the localizations generation tool. Please file an issue '
      'on GitHub with a reproducible sample app and the gen-l10n configuration '
      'that was used.');
}
