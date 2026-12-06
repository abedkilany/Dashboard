import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/l10n/generated/app_localizations.dart';
import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/services/dashboard_v1_gateway.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('synthetic configuration explicitly initializes nullable session policy', () {
    const configuration = DashboardGatewayConfiguration.synthetic();

    expect(configuration.mode, DashboardGatewayMode.synthetic);
    expect(configuration.sessionPolicy, isNull);
    expect(configuration.resolve(), isA<SyntheticDashboardScreenGateway>());
  });

  test('synthetic app constructor remains an explicit sample-data opt in', () {
    const app = DashboardApp.synthetic();

    expect(
      app.gatewayConfiguration?.mode,
      DashboardGatewayMode.synthetic,
    );
    expect(
      app.gatewayConfiguration?.resolve(),
      isA<SyntheticDashboardScreenGateway>(),
    );
  });

  testWidgets('unconfigured startup fails closed and localizes unavailable state in Arabic RTL', (
    tester,
  ) async {
    await tester.pumpWidget(const DashboardApp(locale: Locale('ar')));
    await tester.pumpAndSettle();

    expect(find.byType(ProductDashboardPage), findsOneWidget);
    expect(find.text('لوحة المعلومات غير متاحة حاليًا.'), findsOneWidget);
    expect(find.byType(DashboardKpiWidget), findsNothing);
    expect(find.byType(DashboardChartWidget), findsNothing);
    expect(find.byType(DashboardTableWidget), findsNothing);
    expect(
      Directionality.of(tester.element(find.byType(ProductDashboardPage))),
      TextDirection.rtl,
    );
    expect(
      AppLocalizations.of(tester.element(find.byType(ProductDashboardPage)))
          .dashboardLoadUnavailable,
      'لوحة المعلومات غير متاحة حاليًا.',
    );
  });

  testWidgets('unconfigured startup defaults to English unavailable state', (
    tester,
  ) async {
    await tester.pumpWidget(const DashboardApp());
    await tester.pumpAndSettle();

    expect(find.text('Dashboard is unavailable right now.'), findsOneWidget);
    expect(find.byType(DashboardKpiWidget), findsNothing);
    expect(find.byType(DashboardChartWidget), findsNothing);
    expect(find.byType(DashboardTableWidget), findsNothing);
  });

  test('server-backed configuration without gateway and policy remains rejected', () {
    expect(
      () => const DashboardGatewayConfiguration.serverBacked(
        gateway: null,
        sessionPolicy: null,
      ).resolve(),
      throwsA(isA<StateError>()),
    );
  });
}
