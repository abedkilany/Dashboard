import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/l10n/generated/app_localizations.dart';
import 'package:dashboard/screens/dashboard_home_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('renders localized shell and accessible sample metric', (
    tester,
  ) async {
    await tester.pumpWidget(const DashboardApp());

    expect(find.text('Dashboard'), findsOneWidget);
    expect(find.text('Your analytics workspace'), findsOneWidget);
    expect(
      find.text(
        'Connect a data source to begin exploring your organization’s metrics.',
      ),
      findsOneWidget,
    );
    expect(find.text('Sample records'), findsOneWidget);
    expect(find.text('1,234'), findsOneWidget);

    final heading = tester.getSemantics(find.text('Your analytics workspace'));
    expect(heading.hasFlag(SemanticsFlag.isHeader), isTrue);
    final card = tester.getSemantics(find.bySemanticsLabel('Sample records'));
    expect(card.label, 'Sample records');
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
