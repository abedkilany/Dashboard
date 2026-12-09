import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'l10n/generated/app_localizations.dart';
import 'screens/product_dashboard_page.dart';
import 'screens/dashboard_connection_setup_page.dart';
import 'services/dashboard_v1_gateway.dart';
import 'services/dashboard_management_gateway.dart';

enum DashboardGatewayMode { synthetic, serverBacked, unconfigured }

/// Selects a gateway without allowing an absent production service to fall
/// through to sample data.
class DashboardGatewayConfiguration {
  const DashboardGatewayConfiguration.synthetic({
    this.gateway,
    this.serverOrigin = '',
  })
      : mode = DashboardGatewayMode.synthetic,
        sessionPolicy = null;

  const DashboardGatewayConfiguration.unconfigured({this.serverOrigin = ''})
      : mode = DashboardGatewayMode.unconfigured,
        gateway = null,
        sessionPolicy = null;

  const DashboardGatewayConfiguration.serverBacked({
    required this.gateway,
    required this.sessionPolicy,
    this.serverOrigin = '',
  })
      : mode = DashboardGatewayMode.serverBacked;

  final DashboardGatewayMode mode;
  final String serverOrigin;
  final DashboardScreenGateway? gateway;
  final DashboardSessionPolicy? sessionPolicy;

  DashboardScreenGateway resolve() {
    if (mode == DashboardGatewayMode.unconfigured) {
      return const UnconfiguredDashboardScreenGateway();
    }
    if (mode == DashboardGatewayMode.synthetic) {
      final configured = gateway;
      if (configured != null && configured is! SyntheticDashboardScreenGateway) {
        throw StateError('Synthetic configuration requires a synthetic gateway.');
      }
      return configured ?? SyntheticDashboardScreenGateway();
    }
    final configured = gateway;
    final policy = sessionPolicy;
    if (configured == null || policy == null) {
      throw StateError('A server-backed gateway and session policy are required.');
    }
    if (configured is! DashboardSessionBoundGateway ||
        !identical((configured as DashboardSessionBoundGateway).sessionPolicy, policy)) {
      throw StateError('The gateway is not bound to the configured session policy.');
    }
    return configured;
  }
}

class DashboardApp extends StatelessWidget {
  const DashboardApp({
    this.locale,
    this.gatewayConfiguration,
    this.dashboardId = 'dashboard.default',
    this.managementGateway,
    this.onSignIn,
    this.onSignOut,
    super.key,
  });

  const DashboardApp.synthetic({
    Locale? locale,
    String dashboardId = SyntheticDashboardScreenGateway.dashboardId,
    Key? key,
  })
      : this(
          locale: locale,
          gatewayConfiguration: const DashboardGatewayConfiguration.synthetic(),
          dashboardId: dashboardId,
          key: key,
        );

  DashboardApp.serverBacked({
    required DashboardScreenGateway gateway,
    required DashboardSessionPolicy sessionPolicy,
    required String dashboardId,
    String serverOrigin = '',
    DashboardManagementGateway? managementGateway,
    Future<void> Function(String origin, String token)? onSignIn,
    Future<void> Function()? onSignOut,
    Locale? locale,
    Key? key,
  }) : this(
          locale: locale,
          gatewayConfiguration: DashboardGatewayConfiguration.serverBacked(
            gateway: gateway,
            sessionPolicy: sessionPolicy,
            serverOrigin: serverOrigin,
          ),
          managementGateway: managementGateway,
          onSignIn: onSignIn,
          onSignOut: onSignOut,
          dashboardId: dashboardId,
          key: key,
        );

  final Locale? locale;
  final DashboardGatewayConfiguration? gatewayConfiguration;
  final String dashboardId;
  final DashboardManagementGateway? managementGateway;
  final Future<void> Function(String origin, String token)? onSignIn;
  final Future<void> Function()? onSignOut;

  @override
  Widget build(BuildContext context) {
    final configuration = gatewayConfiguration ??
        const DashboardGatewayConfiguration.unconfigured();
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
      home: configuration.mode == DashboardGatewayMode.unconfigured
          ? DashboardConnectionSetupPage(
              serverOrigin: configuration.serverOrigin,
              dashboardId: dashboardId,
              onSignIn: onSignIn,
            )
          : ProductDashboardPage(
              gateway: configuration.resolve(),
              dashboardId: dashboardId,
              onSignOut: onSignOut,
              managementGateway: managementGateway,
            ),
    );
  }
}
