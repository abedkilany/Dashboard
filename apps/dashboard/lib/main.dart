import 'package:flutter/material.dart';

import 'dashboard_app.dart';

void main() {
  const serverOrigin = String.fromEnvironment('DASHBOARD_API_ORIGIN');
  runApp(const DashboardApp(
    gatewayConfiguration: DashboardGatewayConfiguration.unconfigured(
      serverOrigin: serverOrigin,
    ),
  ));
}
