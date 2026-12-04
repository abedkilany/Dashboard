// Localization accessor source derived from lib/l10n/app_en.arb.
// Regenerate with flutter gen-l10n after the pinned SDK is provisioned.

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

class AppLocalizations {
  AppLocalizations(String locale) : localeName = locale;

  final String localeName;

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  static const List<Locale> supportedLocales = [Locale('en')];

  static AppLocalizations of(BuildContext context) {
    final result = Localizations.of<AppLocalizations>(context, AppLocalizations);
    assert(result != null, 'No AppLocalizations found in context.');
    return result!;
  }

  String get appTitle => 'Dashboard';
  String get welcomeHeading => 'Your analytics workspace';
  String get welcomeBody =>
      'Connect a data source to begin exploring your organization’s metrics.';
  String get sampleCardLabel => 'Sample records';
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) => locale.languageCode == 'en';

  @override
  Future<AppLocalizations> load(Locale locale) =>
      SynchronousFuture<AppLocalizations>(
        AppLocalizations(locale.toLanguageTag()),
      );

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}
