import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/l10n/dashboard_message_resolver.dart';
import 'package:dashboard/l10n/generated/app_localizations.dart';
import 'package:dashboard/l10n/generated/app_localizations_ar.dart';
import 'package:dashboard/l10n/generated/app_localizations_en.dart';
import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

const _untrustedKey = 'secret://synthetic/should-not-be-echoed';

void main() {
  test('every dotted accessibility key resolves in English and Arabic', () {
    final english = AppLocalizationsEn();
    final arabic = AppLocalizationsAr();
    final mappings = <String, String Function(AppLocalizations)>{
      'visualization.type.kpi': (messages) => messages.visualizationTypeKpi,
      'visualization.type.chart': (messages) => messages.visualizationTypeChart,
      'visualization.type.table': (messages) => messages.visualizationTypeTable,
      'visualization.status.complete': (messages) =>
          messages.visualizationStatusComplete,
      'visualization.status.partial': (messages) =>
          messages.visualizationStatusPartial,
      'visualization.status.unavailable': (messages) =>
          messages.visualizationStatusUnavailable,
      'visualization.state.value': (messages) => messages.visualizationStateValue,
      'visualization.state.missing': (messages) =>
          messages.visualizationStateMissing,
      'visualization.state.null': (messages) => messages.visualizationStateNull,
      'visualization.state.invalid': (messages) =>
          messages.visualizationStateInvalid,
      'visualization.state.stale': (messages) => messages.visualizationStateStale,
      'visualization.state.unavailable': (messages) =>
          messages.visualizationStateUnavailable,
      'visualization.state.unsupported': (messages) =>
          messages.visualizationStateUnsupported,
      'dashboard.accessibility.focusHint': (messages) =>
          messages.dashboardAccessibilityFocusHint,
    };

    for (final entry in mappings.entries) {
      expect(
        resolveDashboardMessage(english, entry.key),
        entry.value(english),
        reason: 'English resolver mapping for ${entry.key}',
      );
      expect(
        resolveDashboardMessage(arabic, entry.key),
        entry.value(arabic),
        reason: 'Arabic resolver mapping for ${entry.key}',
      );
    }
    expect(resolveDashboardMessage(english, _untrustedKey),
        english.dashboardUnknownLabel);
    expect(resolveDashboardMessage(arabic, _untrustedKey),
        arabic.dashboardUnknownLabel);
    expect(
      resolveDashboardMessage(
        english,
        _untrustedKey,
        semanticLabels: const {_untrustedKey: _untrustedKey},
      ),
      english.dashboardUnknownLabel,
    );
    expect(
      resolveDashboardMessage(
        english,
        'semantic.customer.label',
        semanticLabels: const {'semantic.customer.label': 'Customer'},
      ),
      'Customer',
    );
  });

  testWidgets('Arabic locale loads Arabic resources and uses RTL direction', (
    tester,
  ) async {
    await tester.pumpWidget(const DashboardApp.synthetic(locale: Locale('ar')));
    await tester.pumpAndSettle();

    expect(find.text('لوحة المعلومات'), findsOneWidget);
    expect(find.text('الطلبات حسب المنطقة'), findsWidgets);
    final context = tester.element(find.byType(ProductDashboardPage));
    expect(Directionality.of(context), TextDirection.rtl);
    expect(AppLocalizations.delegate.isSupported(const Locale('ar')), isTrue);
    expect(AppLocalizations.supportedLocales, contains(const Locale('ar')));
    expect(
      dashboardMessageResolver(context)('visualization.status.partial'),
      'نتائج جزئية',
    );
    expect(
      dashboardMessageResolver(
        context,
        semanticLabels: const {'semantic.customer.label': 'العميل'},
      )('semantic.customer.label'),
      'العميل',
    );
    expect(
      dashboardMessageResolver(context)(_untrustedKey),
      AppLocalizations.of(context).dashboardUnknownLabel,
    );
  });

  testWidgets('unsupported locales retain the English fallback', (tester) async {
    await tester.pumpWidget(const DashboardApp.synthetic(locale: Locale('fr')));
    await tester.pumpAndSettle();

    expect(find.text('Dashboard'), findsOneWidget);
    expect(find.text('Orders by region'), findsWidgets);
    final context = tester.element(find.byType(ProductDashboardPage));
    expect(Directionality.of(context), TextDirection.ltr);
    expect(AppLocalizations.delegate.isSupported(const Locale('fr')), isFalse);
  });
}
