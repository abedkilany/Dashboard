import 'package:flutter/material.dart';

import '../l10n/generated/app_localizations.dart';

class SampleMetricCard extends StatelessWidget {
  const SampleMetricCard({required this.count, super.key});

  final int count;

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    final materialStrings = MaterialLocalizations.of(context);

    return Semantics(
      container: true,
      label: strings.sampleCardLabel,
      value: materialStrings.formatDecimal(count),
      child: Card(
        child: Padding(
          padding: const EdgeInsetsDirectional.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(strings.sampleCardLabel),
              const SizedBox(height: 8),
              Text(
                materialStrings.formatDecimal(count),
                style: Theme.of(context).textTheme.headlineSmall,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
