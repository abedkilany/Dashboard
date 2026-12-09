import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'dashboard_v1_gateway.dart';
import '../screens/product_dashboard_page.dart';

/// Supplies a short-lived credential from the host application's real sign-in
/// integration. This layer never stores or logs credentials.
abstract interface class DashboardAccessTokenProvider {
  Future<String?> accessToken();
}

/// Session gate that rejects missing credentials before a dashboard request.
class ProviderDashboardSessionPolicy implements DashboardSessionPolicy {
  const ProviderDashboardSessionPolicy(this.provider);

  final DashboardAccessTokenProvider provider;

  @override
  Future<void> requireAuthenticatedSession() async {
    final token = await provider.accessToken();
    if (token == null || token.trim().isEmpty) {
      throw const DashboardGatewayException('dashboardLoadUnavailable');
    }
  }
}

/// A concrete `dart:io` transport for the versioned dashboard API.
///
/// Each request obtains a current token from the injected provider. The
/// transport accepts only an origin (no path, query, or fragment), uses bounded
/// response sizes, and never attaches tenant identity supplied by the client.
class IoDashboardV1Transport implements DashboardV1Transport {
  IoDashboardV1Transport({
    required String serverOrigin,
    required DashboardAccessTokenProvider tokenProvider,
    HttpClient? client,
    this.onAuthenticationRejected,
    this.maxJsonRequestBytes = 1024 * 1024,
    this.maxJsonResponseBytes = 5 * 1024 * 1024,
    this.maxBinaryResponseBytes = 10 * 1024 * 1024,
  })  : _origin = _parseOrigin(serverOrigin),
        _tokenProvider = tokenProvider,
        _client = client ?? (HttpClient()..connectionTimeout = const Duration(seconds: 10)) {
    if (maxJsonRequestBytes < 1 || maxJsonResponseBytes < 1 || maxBinaryResponseBytes < 1) {
      throw ArgumentError('Dashboard response limits must be positive.');
    }
  }

  final Uri _origin;
  final DashboardAccessTokenProvider _tokenProvider;
  final HttpClient _client;
  final void Function()? onAuthenticationRejected;
  final int maxJsonResponseBytes;
  final int maxBinaryResponseBytes;
  final int maxJsonRequestBytes;

  static Uri _parseOrigin(String value) {
    final uri = Uri.tryParse(value.trim());
    if (uri == null ||
        !uri.hasAuthority ||
        !{'http', 'https'}.contains(uri.scheme.toLowerCase()) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        (uri.path.isNotEmpty && uri.path != '/') ||
        uri.hasQuery ||
        uri.hasFragment) {
      throw ArgumentError.value(value, 'serverOrigin', 'Expected an HTTP(S) origin.');
    }
    final isLoopback = uri.host.toLowerCase() == 'localhost' ||
        (InternetAddress.tryParse(uri.host)?.isLoopback ?? false);
    if (uri.scheme.toLowerCase() == 'http' && !isLoopback) {
      throw ArgumentError.value(
        value,
        'serverOrigin',
        'HTTPS is required except for literal loopback development origins.',
      );
    }
    return uri.replace(path: '', query: null, fragment: null);
  }

  Uri _endpoint(String path, [Map<String, String> query = const {}]) {
    if (!path.startsWith('/') || path.startsWith('//')) {
      throw ArgumentError.value(path, 'path', 'Expected an absolute API path.');
    }
    final target = _origin.resolve(path);
    if (target.origin != _origin.origin || target.userInfo.isNotEmpty) {
      throw ArgumentError.value(path, 'path', 'API path leaves the configured origin.');
    }
    return target.replace(queryParameters: query.isEmpty ? null : query);
  }

  Future<HttpClientRequest> _open(
    String method,
    String path, {
    Map<String, String> query = const {},
    Map<String, Object?>? body,
  }) async {
    final token = await _tokenProvider.accessToken();
    if (token == null || token.trim().isEmpty || RegExp(r'\s').hasMatch(token)) {
      throw const DashboardGatewayException('dashboardLoadUnavailable');
    }
    final request = await _client
        .openUrl(method, _endpoint(path, query))
        .timeout(const Duration(seconds: 10));
    request.followRedirects = false;
    request.headers
      ..set(HttpHeaders.acceptHeader, body == null ? 'application/json' : 'application/json')
      ..set(HttpHeaders.authorizationHeader, 'Bearer $token');
    if (body != null) {
      final bytes = utf8.encode(jsonEncode(body));
      if (bytes.length > maxJsonRequestBytes) {
        throw const DashboardGatewayException('dashboardInteractionUnavailable');
      }
      request.headers.contentType = ContentType.json;
      request.add(bytes);
    }
    return request;
  }

  Future<Uint8List> _readBounded(HttpClientResponse response, int limit) async {
    if (response.contentLength > limit) {
      await response.listen((_) {}).cancel();
      throw const DashboardGatewayException('dashboardLoadUnavailable');
    }
    final builder = BytesBuilder(copy: false);
    var size = 0;
    await for (final chunk in response.timeout(const Duration(seconds: 20))) {
      size += chunk.length;
      if (size > limit) {
        throw const DashboardGatewayException('dashboardLoadUnavailable');
      }
      builder.add(chunk);
    }
    return builder.takeBytes();
  }

  Future<DashboardJsonResponse> _json(
    String method,
    String path, {
    Map<String, Object?>? body,
    Map<String, String> query = const {},
  }) async {
    final request = await _open(method, path, body: body, query: query);
    final response = await request.close().timeout(const Duration(seconds: 20));
    if (response.statusCode == HttpStatus.unauthorized) {
      onAuthenticationRejected?.call();
    }
    final bytes = await _readBounded(response, maxJsonResponseBytes);
    Map<String, Object?>? decoded;
    if (bytes.isNotEmpty) {
      final value = jsonDecode(utf8.decode(bytes));
      if (value is Map<String, dynamic>) {
        decoded = Map<String, Object?>.from(value);
      }
    }
    return DashboardJsonResponse(statusCode: response.statusCode, body: decoded);
  }

  @override
  Future<DashboardJsonResponse> getJson(String path) => _json('GET', path);

  @override
  Future<DashboardJsonResponse> postJson(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  }) =>
      _json('POST', path, body: body, query: queryParameters);

  @override
  Future<DashboardJsonResponse> putJson(
    String path, {
    required Map<String, Object?> body,
  }) =>
      _json('PUT', path, body: body);

  @override
  Future<DashboardBinaryResponse> postBinary(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  }) async {
    final request = await _open('POST', path, body: body, query: queryParameters);
    final response = await request.close().timeout(const Duration(seconds: 20));
    if (response.statusCode == HttpStatus.unauthorized) {
      onAuthenticationRejected?.call();
    }
    final bytes = await _readBounded(response, maxBinaryResponseBytes);
    return DashboardBinaryResponse(
      statusCode: response.statusCode,
      bytes: bytes,
      headers: {
        HttpHeaders.contentTypeHeader: response.headers.contentType?.mimeType ?? '',
        HttpHeaders.contentDisposition: response.headers.value(HttpHeaders.contentDispositionHeader) ?? '',
      },
    );
  }

  void close({bool force = false}) => _client.close(force: force);
}

/// Explicit unavailable export integration. The app reports this capability as
/// unavailable until a reviewed Windows file-save adapter is supplied.
class UnavailableDashboardExportSink implements DashboardExportSink {
  const UnavailableDashboardExportSink();

  @override
  Future<void> save({
    required Uint8List bytes,
    required String filename,
    required String contentType,
  }) =>
      Future.error(const DashboardGatewayException('dashboardExportUnavailable'));
}
