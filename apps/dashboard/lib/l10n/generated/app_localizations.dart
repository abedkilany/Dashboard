// Manually synchronized with app_en.arb and app_ar.arb for P06-T04.
// Flutter localization generation was not run; see DASHBOARD-ACCESSIBILITY.md.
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
    Locale('ar'),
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

  /// Accessible type name for a KPI visualization.
  String get visualizationTypeKpi;

  /// Accessible type name for a chart visualization.
  String get visualizationTypeChart;

  /// Accessible type name for a table visualization.
  String get visualizationTypeTable;

  /// Accessible status for a complete visualization result.
  String get visualizationStatusComplete;

  /// Accessible status for a partial visualization result.
  String get visualizationStatusPartial;

  /// Accessible status when no visualization result is available.
  String get visualizationStatusUnavailable;

  /// Accessible state label for a valid KPI value.
  String get visualizationStateValue;

  /// Accessible state label for a missing value.
  String get visualizationStateMissing;

  /// Accessible state label for a null value.
  String get visualizationStateNull;

  /// Accessible state label for an invalid value.
  String get visualizationStateInvalid;

  /// Accessible state label for a stale value.
  String get visualizationStateStale;

  /// Accessible state label for an unavailable value.
  String get visualizationStateUnavailable;

  /// Accessible state label for an unsupported value.
  String get visualizationStateUnsupported;

  /// Keyboard and screen reader guidance for a dashboard visualization.
  String get dashboardAccessibilityFocusHint;

  /// Safe generic label when a visualization message key is unknown.
  String get dashboardUnknownLabel;

  String get dashboardSampleNotice;
  String get dashboardFilterHeading;
  String get dashboardRegion;
  String get dashboardAllRegions;
  String get dashboardNorth;
  String get dashboardSouth;
  String get dashboardApplyFilter;
  String get dashboardExportPage;
  String get dashboardOrders;
  String get dashboardAverageOrder;
  String get dashboardOrdersTrend;
  String get dashboardMonth;
  String get dashboardJanuary;
  String get dashboardFebruary;
  String get dashboardMarch;
  String get dashboardOrdersByRegion;
  String get dashboardLoadUnavailable;
  String get dashboardFilterApplied;
  String get dashboardInteractionUnavailable;
  String get dashboardExportRequested;
  String get dashboardExportUnavailable;
  String get dashboardYes;
  String get dashboardNo;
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
      <String>['en', 'ar'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'ar':
      return AppLocalizationsAr();
  }

  throw FlutterError(
      'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
      'an issue with the localizations generation tool. Please file an issue '
      'on GitHub with a reproducible sample app and the gen-l10n configuration '
      'that was used.');
}
