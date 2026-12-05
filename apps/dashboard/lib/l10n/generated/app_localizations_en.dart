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
}
