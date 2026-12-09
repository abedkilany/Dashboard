import 'package:flutter/material.dart';

import '../l10n/generated/app_localizations.dart';
import 'product_dashboard_page.dart';

/// Makes missing runtime configuration visible before the dashboard is opened.
class DashboardConnectionSetupPage extends StatelessWidget {
  const DashboardConnectionSetupPage({
    required this.serverOrigin,
    required this.dashboardId,
    super.key,
  });

  final String serverOrigin;
  final String dashboardId;

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    final configuredOrigin = serverOrigin.trim();
    return Scaffold(
      appBar: AppBar(title: Text(strings.appTitle)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 720),
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsetsDirectional.all(24),
              children: [
                Semantics(
                  header: true,
                  child: Text(
                    strings.connectionSetupHeading,
                    style: Theme.of(context).textTheme.headlineMedium,
                  ),
                ),
                const SizedBox(height: 12),
                Text(strings.connectionSetupBody),
                const SizedBox(height: 24),
                Text(strings.connectionServerOrigin,
                    style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                SelectableText(
                  configuredOrigin.isEmpty
                      ? strings.connectionOriginMissing
                      : configuredOrigin,
                  textDirection: TextDirection.ltr,
                ),
                const SizedBox(height: 20),
                Text(strings.connectionSessionMissing),
                const SizedBox(height: 24),
                Align(
                  alignment: AlignmentDirectional.centerStart,
                  child: TextButton.icon(
                    onPressed: () {
                      Navigator.of(context).push(MaterialPageRoute<void>(
                        builder: (_) => ProductDashboardPage(
                          gateway: const UnconfiguredDashboardScreenGateway(),
                          dashboardId: dashboardId,
                        ),
                      ));
                    },
                    icon: const Icon(Icons.dashboard_outlined),
                    label: Text(strings.connectionOpenDashboard),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
