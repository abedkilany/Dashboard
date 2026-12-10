import 'dart:ui' show SemanticsFlag;

import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/l10n/generated/app_localizations.dart';
import 'package:dashboard/screens/dashboard_home_page.dart';
import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('app shell renders the integrated product dashboard', (
    tester,
  ) async {
    await tester.pumpWidget(const DashboardApp.synthetic());
    await tester.pumpAndSettle();

    expect(find.text('Dashboard'), findsOneWidget);
    expect(find.byType(ProductDashboardPage), findsOneWidget);
    expect(find.byType(DashboardKpiWidget), findsNWidgets(2));
    expect(find.byType(DashboardChartWidget), findsOneWidget);
    expect(find.byType(DashboardTableWidget), findsOneWidget);

    final tableTitle = find.descendant(
      of: find.byType(DashboardTableWidget),
      matching: find.text('Orders by region'),
    );
    expect(tableTitle, findsOneWidget);
    final heading = tester.getSemantics(tableTitle);
    expect(heading.hasFlag(SemanticsFlag.isHeader), isTrue);
    expect(find.text('Orders by region'), findsWidgets);
  });

  testWidgets('shell layout inherits RTL direction and uses directional padding', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        locale: const Locale('en'),
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        supportedLocales: AppLocalizations.supportedLocales,
        builder: (context, child) => Directionality(
          textDirection: TextDirection.rtl,
          child: child!,
        ),
        home: const DashboardHomePage(),
      ),
    );

    expect(
      Directionality.of(tester.element(find.byType(DashboardHomePage))),
      TextDirection.rtl,
    );
    expect(find.text('Your analytics workspace'), findsOneWidget);
    expect(find.text('1,234'), findsOneWidget);
  });
}
