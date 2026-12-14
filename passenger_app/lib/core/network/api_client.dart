import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../errors/api_exception.dart';
import '../storage/auth_storage.dart';

/// Centralized API client for the Smart MSRTC FastAPI backend.
///
/// Responsibilities: base-URL handling (mutable at runtime from the Profile
/// screen), Bearer header injection, timeouts, envelope unwrapping and
/// uniform error mapping. Retry is deliberately *not* automatic: only safe
/// idempotent reads could be retried, and the UI exposes explicit retry
/// actions instead of hidden replays.
class ApiClient {
  ApiClient({
    required this.baseUrl,
    http.Client? httpClient,
    this.storage,
    this.timeout = const Duration(seconds: 20),
  }) : _http = httpClient ?? http.Client();

  String baseUrl;
  final Duration timeout;
  final AuthStorage? storage;
  final http.Client _http;

  Uri _uri(String path, [Map<String, String>? query]) {
    final base = baseUrl.endsWith('/')
        ? baseUrl.substring(0, baseUrl.length - 1)
        : baseUrl;
    return Uri.parse('$base$path').replace(
      queryParameters: (query == null || query.isEmpty) ? null : query,
    );
  }

  Future<Map<String, String>> _headers({bool authenticated = false}) async {
    final headers = <String, String>{
      'Accept': 'application/json',
      'Content-Type': 'application/json',
    };
    if (authenticated) {
      final token = await storage?.readToken();
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  Future<dynamic> request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    Map<String, String>? query,
    bool authenticated = false,
  }) async {
    final uri = _uri(path, query);
    try {
      final headers = await _headers(authenticated: authenticated);
      final response = switch (method) {
        'GET' => await _http.get(uri, headers: headers).timeout(timeout),
        'POST' => await _http
            .post(uri, headers: headers, body: jsonEncode(body ?? {}))
            .timeout(timeout),
        'PATCH' => await _http
            .patch(uri, headers: headers, body: jsonEncode(body ?? {}))
            .timeout(timeout),
        _ => throw ApiException('Unsupported method $method'),
      };
      return _unwrap(response);
    } on ApiException {
      rethrow;
    } on SocketException {
      throw ApiException(
        'Cannot reach the server. Check the backend connection in Profile.',
        code: 'NETWORK_ERROR',
      );
    } on FormatException {
      throw ApiException('The server returned an invalid response.',
          code: 'BAD_RESPONSE');
    }
  }

  dynamic _unwrap(http.Response response) {
    dynamic decoded;
    try {
      decoded = jsonDecode(response.body);
    } on FormatException {
      if (response.statusCode >= 400) {
        throw ApiException(
          'Request failed (HTTP ${response.statusCode}).',
          statusCode: response.statusCode,
        );
      }
      throw ApiException('The server returned an invalid response.',
          code: 'BAD_RESPONSE');
    }
    if (decoded is Map<String, dynamic>) {
      if (decoded['success'] == true) return decoded['data'];
      throw ApiException.fromEnvelope(decoded, statusCode: response.statusCode);
    }
    if (response.statusCode >= 400) {
      throw ApiException(
        'Request failed (HTTP ${response.statusCode}).',
        statusCode: response.statusCode,
      );
    }
    return decoded;
  }

  Future<dynamic> get(String path,
          {Map<String, String>? query, bool authenticated = false}) =>
      request('GET', path, query: query, authenticated: authenticated);

  Future<dynamic> post(
    String path, {
    Map<String, dynamic>? body,
    bool authenticated = false,
  }) =>
      request('POST', path, body: body, authenticated: authenticated);

  Future<dynamic> patch(
    String path, {
    Map<String, dynamic>? body,
    bool authenticated = false,
  }) =>
      request('PATCH', path, body: body, authenticated: authenticated);

  /// Connection probe used by the Profile screen ("Test connection").
  Future<Map<String, dynamic>> testConnection() async {
    final data = await get('/health');
    return data is Map<String, dynamic> ? data : <String, dynamic>{};
  }
}
