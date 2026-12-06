import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'l10n/generated/app_localizations.dart';
import 'screens/product_dashboard_page.dart';

enum DashboardGatewayMode { synthetic, serverBacked }

/// Selects a gateway without allowing an absent production service to fall
/// through to sample data.
class DashboardGatewayConfiguration {
  const DashboardGatewayConfiguration.synthetic({this.gateway})
      : mode = DashboardGatewayMode.synthetic;

  const DashboardGatewayConfiguration.serverBacked({required this.gateway})
      : mode = DashboardGatewayMode.serverBacked;

  final DashboardGatewayMode mode;
  final DashboardScreenGateway? gateway;

  DashboardScreenGateway resolve() {
    if (mode == DashboardGatewayMode.synthetic) {
      return gateway ?? SyntheticDashboardScreenGateway();
    }
    final configured = gateway;
    if (configured == null) {
      throw StateError('A server-backed dashboard gateway is required.');
    }
    return configured;
  }
}

class DashboardApp extends StatelessWidget {
  const DashboardApp({
    this.locale,
    this.dashboardGateway,
    this.gatewayConfiguration,
    this.dashboardId = SyntheticDashboardScreenGateway.dashboardId,
    super.key,
  });

  final Locale? locale;
  final DashboardScreenGateway? dashboardGateway;
  final DashboardGatewayConfiguration? gatewayConfiguration;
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
        gateway: dashboardGateway ??
            (gatewayConfiguration ??
                    const DashboardGatewayConfiguration.synthetic())
                .resolve(),
        dashboardId: dashboardId,
      ),
    );
  }
}
