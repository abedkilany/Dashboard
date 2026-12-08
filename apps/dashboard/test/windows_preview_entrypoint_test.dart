import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/main_preview.dart' as preview;
import 'package:dashboard/services/dashboard_v1_gateway.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('explicit preview uses English and synthetic data only', (tester) async {
    preview.main();
    await tester.pumpAndSettle();
    final app = tester.widget<DashboardApp>(find.byType(DashboardApp));
    expect(app.locale, const Locale('en'));
    expect(app.gatewayConfiguration?.mode, DashboardGatewayMode.synthetic);
    expect(app.gatewayConfiguration?.sessionPolicy, isNull);
    expect(app.gatewayConfiguration?.resolve(), isA<SyntheticDashboardScreenGateway>());
    expect(find.text('Synthetic sample data. No live source is connected.'), findsOneWidget);
    expect(find.byType(DashboardKpiWidget), findsWidgets);
  });
}
