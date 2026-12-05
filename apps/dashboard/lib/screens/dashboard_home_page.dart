import 'package:flutter/material.dart';

import '../l10n/generated/app_localizations.dart';
import '../widgets/sample_metric_card.dart';

class DashboardHomePage extends StatelessWidget {
  const DashboardHomePage({super.key});

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(strings.appTitle)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 720),
            child: ListView(
              padding: const EdgeInsetsDirectional.all(24),
              children: [
                Semantics(
                  header: true,
                  child: Text(
                    strings.welcomeHeading,
                    style: Theme.of(context).textTheme.headlineMedium,
                  ),
                ),
                const SizedBox(height: 12),
                Text(strings.welcomeBody),
                const SizedBox(height: 24),
                const SampleMetricCard(count: 1234),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
