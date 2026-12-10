import 'dart:convert';
import 'dart:io';

import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/services/dashboard_runtime_session.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late HttpServer server;
  late DashboardRuntimeSession session;
  late DateTime currentTime;
  final receivedAuthorization = <String?>[];

  setUp(() async {
    receivedAuthorization.clear();
    currentTime = DateTime.utc(2026, 1, 1);
    server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    session = DashboardRuntimeSession(utcNow: () => currentTime);
    server.listen((request) async {
      receivedAuthorization.add(request.headers.value(HttpHeaders.authorizationHeader));
      if (request.method == 'POST' && request.uri.path == '/api/v1/sessions') {
        final input = jsonDecode(await utf8.decoder.bind(request).join()) as Map;
        if (input['token'] == 'accepted-token') {
          request.response.statusCode = HttpStatus.created;
          request.response.headers.contentType = ContentType.json;
          request.response.write(jsonEncode({
            'expires_at': currentTime.add(const Duration(minutes: 5)).toIso8601String(),
          }));
        } else {
          request.response.statusCode = HttpStatus.unauthorized;
        }
      } else if (request.method == 'DELETE' && request.uri.path == '/api/v1/sessions/current') {
        request.response.statusCode = HttpStatus.noContent;
      } else {
        request.response.statusCode = HttpStatus.notFound;
      }
      await request.response.close();
    });
  });

  tearDown(() async {
    session.close();
    await server.close(force: true);
  });

  test('sign-in keeps token in memory and logout clears it after server revocation', () async {
    final origin = 'http://${server.address.address}:${server.port}';
    await session.signIn(serverOrigin: origin, token: 'accepted-token');

    expect(await session.accessToken(), 'accepted-token');
    expect(session.expiresAt, isNotNull);
    expect(receivedAuthorization.first, isNull,
        reason: 'The bootstrap token must be sent in the request body only.');

    await session.signOut();

    expect(receivedAuthorization.last, 'Bearer accepted-token');
    expect(await session.accessToken(), isNull);
    expect(session.isAuthenticated, isFalse);
  });

  test('denied sign-in does not install a session', () async {
    await expectLater(
      session.signIn(
        serverOrigin: 'http://${server.address.address}:${server.port}',
        token: 'rejected-token',
      ),
      throwsA(isA<DashboardGatewayException>()),
    );

    expect(await session.accessToken(), isNull);
    expect(session.isAuthenticated, isFalse);
  });

  test('remote plain HTTP origins are rejected before a request is sent', () async {
    await expectLater(
      session.signIn(serverOrigin: 'http://example.invalid', token: 'accepted-token'),
      throwsA(isA<DashboardGatewayException>()),
    );
    expect(receivedAuthorization, isEmpty);
  });

  test('expired session is cleared before a protected request can use it', () async {
    await session.signIn(
      serverOrigin: 'http://${server.address.address}:${server.port}',
      token: 'accepted-token',
    );
    currentTime = currentTime.add(const Duration(minutes: 6));

    expect(await session.accessToken(), isNull);
    await expectLater(
      session.requireAuthenticatedSession(),
      throwsA(isA<DashboardGatewayException>()),
    );
  });
}
