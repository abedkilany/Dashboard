// Manually synchronized with app_en.arb for P06-T04; gen-l10n was not run.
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
}
