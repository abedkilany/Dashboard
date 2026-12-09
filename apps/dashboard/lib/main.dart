import 'dart:async';

import 'package:flutter/material.dart';

import 'dashboard_app.dart';
import 'services/dashboard_file_selector_export_sink.dart';
import 'services/dashboard_http_runtime.dart';
import 'services/dashboard_management_gateway.dart';
import 'services/dashboard_runtime_session.dart';
import 'services/dashboard_v1_gateway.dart';

void main() {
  const serverOrigin = String.fromEnvironment('DASHBOARD_API_ORIGIN');
  runApp(DashboardRuntimeRoot(initialOrigin: serverOrigin));
}

/// Product runtime composition. API origin is configurable in the sign-in
/// screen; the opaque bearer remains in memory for the lifetime of the process.
class DashboardRuntimeRoot extends StatefulWidget {
  const DashboardRuntimeRoot({required this.initialOrigin, super.key});

  final String initialOrigin;

  @override
  State<DashboardRuntimeRoot> createState() => _DashboardRuntimeRootState();
}

class _DashboardRuntimeRootState extends State<DashboardRuntimeRoot> {
  final DashboardRuntimeSession _session = DashboardRuntimeSession();
  late String _lastOrigin;
  Timer? _expiryTimer;
  IoDashboardV1Transport? _transport;
  DashboardV1Gateway? _gateway;
  DashboardV1ManagementGateway? _managementGateway;

  @override
  void initState() {
    super.initState();
    _lastOrigin = widget.initialOrigin;
  }

  Future<void> _signIn(String origin, String token) async {
    await _session.signIn(serverOrigin: origin, token: token);
    _lastOrigin = origin;
    _scheduleExpiry();
    if (mounted) setState(() {});
  }

  void _scheduleExpiry() {
    _expiryTimer?.cancel();
    final expiresAt = _session.expiresAt;
    if (expiresAt == null) return;
    final remaining = expiresAt.difference(DateTime.now().toUtc());
    _expiryTimer = Timer(remaining.isNegative ? Duration.zero : remaining, () {
      _session.invalidate();
      _disposeTransport();
      if (mounted) setState(() {});
    });
  }

  Future<void> _signOut() async {
    _expiryTimer?.cancel();
    await _session.signOut();
    _disposeTransport();
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final origin = _session.serverOrigin ?? _lastOrigin;
    if (!_session.isAuthenticated) {
      return DashboardApp(
        gatewayConfiguration: DashboardGatewayConfiguration.unconfigured(
          serverOrigin: origin,
        ),
        onSignIn: _signIn,
      );
    }
    _ensureTransport(origin);
    return DashboardApp.serverBacked(
      gateway: _gateway!,
      sessionPolicy: _session,
      managementGateway: _managementGateway,
      dashboardId: 'dashboard.default',
      serverOrigin: origin,
      onSignOut: _signOut,
    );
  }

  void _ensureTransport(String origin) {
    if (_transport != null) return;
    final transport = IoDashboardV1Transport(
      serverOrigin: origin,
      tokenProvider: _session,
      onAuthenticationRejected: _handleAuthenticationRejected,
    );
    _transport = transport;
    _gateway = DashboardV1Gateway(
      transport: transport,
      sessionPolicy: _session,
      exportSink: FileSelectorDashboardExportSink(),
    );
    _managementGateway = DashboardV1ManagementGateway(
      transport: transport,
      sessionPolicy: _session,
    );
  }

  void _handleAuthenticationRejected() {
    _session.invalidate();
    _disposeTransport();
    if (mounted) setState(() {});
  }

  void _disposeTransport() {
    _transport?.close(force: true);
    _transport = null;
    _gateway = null;
    _managementGateway = null;
  }

  @override
  void dispose() {
    _expiryTimer?.cancel();
    _disposeTransport();
    _session.close();
    super.dispose();
  }
}
