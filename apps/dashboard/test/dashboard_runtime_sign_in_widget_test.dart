import 'package:dashboard/dashboard_app.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('sign-in masks the token and hands it to the runtime callback', (tester) async {
    String? receivedOrigin;
    String? receivedToken;
    await tester.pumpWidget(DashboardApp(
      gatewayConfiguration: const DashboardGatewayConfiguration.unconfigured(
        serverOrigin: 'https://analytics.example.test',
      ),
      onSignIn: (origin, token) async {
        receivedOrigin = origin;
        receivedToken = token;
      },
    ));

    final fields = tester.widgetList<TextFormField>(find.byType(TextFormField)).toList();
    expect(fields, hasLength(2));
    final tokenEditor = find.descendant(
      of: find.byType(TextFormField).last,
      matching: find.byType(EditableText),
    );
    expect(tester.widget<EditableText>(tokenEditor).obscureText, isTrue);
    await tester.enterText(find.byType(TextFormField).first, 'https://pilot.example.test');
    await tester.enterText(find.byType(TextFormField).last, 'short-lived-pilot-token');
    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle();

    expect(receivedOrigin, 'https://pilot.example.test');
    expect(receivedToken, 'short-lived-pilot-token');
    expect(tester.widget<EditableText>(tokenEditor).controller.text, isEmpty);
    expect(find.text('short-lived-pilot-token'), findsNothing);
  });
}
