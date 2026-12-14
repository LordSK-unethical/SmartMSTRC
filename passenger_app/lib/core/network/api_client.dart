import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../errors/api_exception.dart';
import '../storage/auth_storage.dart';

/// HTTP transport for the Smart MSRTC backend.
///
/// - Sends `Authorization: Bearer` only for calls marked `authenticated`.
/// - Unwraps the success envelope `{success, message, data, meta}` to `data`.
/// - Decodes bodies as UTF-8 explicitly: the backend answers
///   `application/json` without a charset, and `http` would otherwise fall
///   back to Latin-1 and corrupt Marathi place names.
/// - Maps HTTP, envelope and transport failures to [ApiException].
/// - Applies one overall timeout per request and never retries automatically;
///   screens offer an explicit Retry action instead.
/// - Calls [onUnauthorized] when an authenticated request is rejected with 401,
///   so an expired or revoked token ends the local session.
class ApiClient {
  ApiClient({
    required String baseUrl,
    http.Client? httpClient,
    this.storage,
    this.timeout = const Duration(seconds: 15),
  })  : _baseUrl = baseUrl.trim(),
        _http = httpClient ?? http.Client();

  String _baseUrl;
  final Duration timeout;
  final AuthStorage? storage;
  final http.Client _http;

  void Function()? onUnauthorized;

  String get baseUrl => _baseUrl;

  set baseUrl(String value) => _baseUrl = value.trim();

  /// Builds the absolute URI for [path] (which must start with `/`).
  Uri uriFor(String path, [Map<String, String?>? query]) {
    final base = _baseUrl.endsWith('/')
        ? _baseUrl.substring(0, _baseUrl.length - 1)
        : _baseUrl;
    final parsed = Uri.tryParse(base);
    if (parsed == null || !parsed.hasScheme || parsed.host.isEmpty) {
      throw ApiException('The backend address is not configured correctly.');
    }
    final params = <String, String>{};
    if (query != null) {
      for (final entry in query.entries) {
        final value = entry.value;
        if (value != null && value.isNotEmpty) params[entry.key] = value;
      }
    }
    return Uri.parse('$base$path').replace(
      queryParameters: params.isEmpty ? null : params,
    );
  }

  Future<dynamic> get(
    String path, {
    Map<String, String?>? query,
    bool authenticated = false,
  }) =>
      _send('GET', path, query: query, authenticated: authenticated);

  Future<dynamic> post(
    String path, {
    Object? body,
    bool authenticated = false,
  }) =>
      _send('POST', path, body: body, authenticated: authenticated);

  Future<dynamic> patch(
    String path, {
    Object? body,
    bool authenticated = false,
  }) =>
      _send('PATCH', path, body: body, authenticated: authenticated);

  void dispose() => _http.close();

  Future<dynamic> _send(
    String method,
    String path, {
    Map<String, String?>? query,
    Object? body,
    required bool authenticated,
  }) {
    return _run(() async {
      final uri = uriFor(path, query);
      final headers = await _headers(
        authenticated: authenticated,
        hasBody: body != null,
      );
      final encoded = body == null ? null : jsonEncode(body);
      final http.Response response = switch (method) {
        'GET' => await _http.get(uri, headers: headers),
        'POST' => await _http.post(uri, headers: headers, body: encoded),
        'PATCH' => await _http.patch(uri, headers: headers, body: encoded),
        _ => throw ArgumentError.value(method, 'method'),
      };
      if (authenticated && response.statusCode == 401) {
        onUnauthorized?.call();
      }
      return _decode(response);
    });
  }

  Future<Map<String, String>> _headers({
    required bool authenticated,
    required bool hasBody,
  }) async {
    final headers = <String, String>{'Accept': 'application/json'};
    if (hasBody) {
      headers['Content-Type'] = 'application/json; charset=utf-8';
    }
    if (authenticated) {
      final token = await storage?.readToken();
      if (token == null || token.isEmpty) {
        throw ApiException(
          'Your session has expired. Please sign in again.',
          statusCode: 401,
        );
      }
      headers['Authorization'] = 'Bearer $token';
    }
    return headers;
  }

  dynamic _decode(http.Response response) {
    final status = response.statusCode;
    if (status < 200 || status >= 300) throw _errorFor(response);
    final text = _utf8Body(response);
    if (text.trim().isEmpty) return null;
    final Object? decoded;
    try {
      decoded = jsonDecode(text);
    } on FormatException {
      throw ApiException('Unexpected response from the server.', statusCode: status);
    }
    if (decoded is Map<String, dynamic>) {
      if (decoded['success'] == false) {
        throw ApiException.fromEnvelope(decoded, statusCode: status);
      }
      if (decoded.containsKey('data')) return decoded['data'];
    }
    return decoded;
  }

  ApiException _errorFor(http.Response response) {
    try {
      final decoded = jsonDecode(_utf8Body(response));
      if (decoded is Map<String, dynamic>) {
        return ApiException.fromEnvelope(decoded, statusCode: response.statusCode);
      }
    } on FormatException {
      // Fall through to the generic status message below.
    }
    return ApiException(
      'Request failed (HTTP ${response.statusCode}).',
      statusCode: response.statusCode,
    );
  }

  String _utf8Body(http.Response response) =>
      utf8.decode(response.bodyBytes, allowMalformed: true);

  Future<T> _run<T>(Future<T> Function() action) async {
    try {
      return await action().timeout(timeout);
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw ApiException.timeout();
    } on http.ClientException {
      throw ApiException.network(
        kIsWeb
            ? 'Cannot reach the server. Check the backend address and that it allows this web origin.'
            : 'Cannot reach the server. Check your connection and the backend address.',
      );
    } on FormatException {
      throw ApiException('Unexpected response from the server.');
    } on Exception {
      throw ApiException.network('Network error. Please try again.');
    }
  }
}
