import 'package:flutter/material.dart';

final _opaqueId = RegExp(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$');

typedef DashboardProvenanceMessageResolver = String Function(String messageKey);
typedef DashboardProvenanceValueFormatter = String Function(
  BuildContext context,
  Object value,
);

/// Explicit allowlisted provenance fields for a dashboard export/view.
/// Tenant IDs, query text, raw source values, cursors, and backend errors are
/// intentionally absent from this presentation contract.
class DashboardExportProvenance {
  DashboardExportProvenance({
    required this.dashboardRevision,
    required this.kpiId,
    required this.kpiVersion,
    required this.modelId,
    required this.modelRevision,
    required this.datasetId,
    required this.datasetRevision,
    required this.sourceId,
    required this.sourceRevision,
    this.asOf,
    required List<String> lineageIds,
    required this.resultStatus,
    required this.hasMore,
  }) : lineageIds = List.unmodifiable(lineageIds) {
    if (dashboardRevision < 1 ||
        kpiVersion < 1 ||
        modelRevision < 1 ||
        datasetRevision < 0 ||
        sourceRevision < 1) {
      throw ArgumentError(
        'Provenance revisions are outside their valid range.',
      );
    }
    if (asOf != null && !asOf!.isUtc) {
      throw ArgumentError.value(asOf, 'asOf', 'Snapshot time must be UTC.');
    }
    if ([kpiId, modelId, datasetId, sourceId, ...this.lineageIds]
        .any((value) => !_opaqueId.hasMatch(value))) {
      throw ArgumentError('Provenance identifiers must be opaque IDs.');
    }
    if (this.lineageIds.isEmpty ||
        this.lineageIds.length > 256 ||
        this.lineageIds.toSet().length != this.lineageIds.length) {
      throw ArgumentError.value(
        lineageIds,
        'lineageIds',
        'Lineage IDs must be unique and within the export limit.',
      );
    }
    if (!{'complete', 'partial', 'unavailable'}.contains(resultStatus)) {
      throw ArgumentError.value(resultStatus, 'resultStatus');
    }
  }

  final int dashboardRevision;
  final String kpiId;
  final int kpiVersion;
  final String modelId;
  final int modelRevision;
  final String datasetId;
  final int datasetRevision;
  final String sourceId;
  final int sourceRevision;
  final DateTime? asOf;
  final List<String> lineageIds;
  final String resultStatus;
  final bool hasMore;
}

/// Displays revision and lineage metadata through caller-provided localization.
class DashboardProvenanceWidget extends StatelessWidget {
  const DashboardProvenanceWidget({
    required this.data,
    required this.resolveMessage,
    required this.formatValue,
    super.key,
  });

  final DashboardExportProvenance data;
  final DashboardProvenanceMessageResolver resolveMessage;
  final DashboardProvenanceValueFormatter formatValue;

  @override
  Widget build(BuildContext context) {
    return KeyedSubtree(
      key: const ValueKey('dashboard.provenance'),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _entry(
                context,
                'dashboard.provenance.dashboardRevision',
                data.dashboardRevision,
              ),
              _entry(
                context,
                'dashboard.provenance.kpi',
                '${data.kpiId}@${data.kpiVersion}',
              ),
              _entry(
                context,
                'dashboard.provenance.model',
                '${data.modelId}@${data.modelRevision}',
              ),
              _entry(
                context,
                'dashboard.provenance.dataset',
                '${data.datasetId}@${data.datasetRevision}',
              ),
              _entry(
                context,
                'dashboard.provenance.source',
                '${data.sourceId}@${data.sourceRevision}',
              ),
              if (data.asOf != null)
                _entry(context, 'dashboard.provenance.asOf', data.asOf!),
              _entry(context, 'dashboard.provenance.resultStatus', data.resultStatus),
              _entry(context, 'dashboard.provenance.hasMore', data.hasMore),
              _entry(context, 'dashboard.provenance.lineage', data.lineageIds.join(', ')),
            ],
          ),
        ),
      ),
    );
  }

  Widget _entry(BuildContext context, String key, Object value) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 2),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: Text(resolveMessage(key))),
            const SizedBox(width: 12),
            Flexible(child: Text(formatValue(context, value))),
          ],
        ),
      );
}
