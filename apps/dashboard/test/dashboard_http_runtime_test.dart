import 'dart:io';

import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/services/dashboard_http_runtime.dart';
import 'package:dashboard/services/dashboard_v1_gateway.dart';
import 'package:flutter_test/flutter_test.dart';

class _TokenProvider implements DashboardAccessTokenProvider {
  _TokenProvider(this.token);
  final String? token;

  @override
  Future<String?> accessToken() async => token;
}

void main() {
  late HttpServer server;
  late int requestCount;
  late String? receivedAuthorization;
  late String? receivedTenant;

  setUp(() async {
    requestCount = 0;
    receivedAuthorization = null;
    receivedTenant = null;
    server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    server.listen((request) async {
      requestCount++;
      receivedAuthorization = request.headers.value(HttpHeaders.authorizationHeader);
      receivedTenant = request.headers.value('x-tenant-id');
      if (request.uri.path == '/redirect') {
        request.response.statusCode = HttpStatus.found;
        request.response.headers.set(HttpHeaders.locationHeader, '/target');
      } else if (request.uri.path == '/oversized') {
        request.response.write('123456789');
      } else {
        request.response.write('ok');
      }
      await request.response.close();
    });
  });

  tearDown(() => server.close(force: true));

  IoDashboardV1Transport transport({
    int maxRequestBytes = 1024,
    int maxResponseBytes = 1024,
  }) =>
      IoDashboardV1Transport(
        serverOrigin: 'http://${server.address.address}:${server.port}',
        tokenProvider: _TokenProvider('in-memory-token'),
        maxJsonRequestBytes: maxRequestBytes,
        maxJsonResponseBytes: maxResponseBytes,
      );

  test('transport does not follow redirects and bounds JSON response bytes', () async {
    final client = transport(maxResponseBytes: 8);
    addTearDown(client.close);

    final redirect = await client.getJson('/redirect');
    expect(redirect.statusCode, HttpStatus.found);
    expect(receivedAuthorization, 'Bearer in-memory-token');
    expect(receivedTenant, isNull);
    expect(requestCount, 1, reason: 'The redirect target must not receive a bearer token.');

    await expectLater(
      client.getJson('/oversized'),
      throwsA(isA<DashboardGatewayException>()),
    );
  });

  test('oversized JSON requests fail before reaching the server', () async {
    final client = transport(maxRequestBytes: 8);
    addTearDown(client.close);

    await expectLater(
      client.postJson('/bounded', body: {'payload': 'too large'}),
      throwsA(isA<DashboardGatewayException>()),
    );
    expect(requestCount, 0);
  });
}
