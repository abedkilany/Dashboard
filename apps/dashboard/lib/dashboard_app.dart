import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'l10n/generated/app_localizations.dart';
import 'screens/product_dashboard_page.dart';

class DashboardApp extends StatelessWidget {
  const DashboardApp({
    this.locale,
    this.dashboardGateway,
    this.dashboardId = SyntheticDashboardScreenGateway.dashboardId,
    super.key,
  });

  final Locale? locale;
  final DashboardScreenGateway? dashboardGateway;
  final String dashboardId;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      locale: locale,
      onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      theme: ThemeData(colorSchemeSeed: const Color(0xFF315C9B)),
      home: ProductDashboardPage(
        gateway: dashboardGateway ?? SyntheticDashboardScreenGateway(),
        dashboardId: dashboardId,
      ),
    );
  }
}
