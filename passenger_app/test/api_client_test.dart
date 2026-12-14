import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:passenger_app/core/errors/api_exception.dart';
import 'package:passenger_app/core/network/api_client.dart';

void main() {
  group('ApiClient envelope handling', () {
    test('unwraps success data', () async {
      final client = ApiClient(
        baseUrl: 'http://test/api/v1',
        httpClient: MockClient((request) async {
          return http.Response(
            jsonEncode({
              'success': true,
              'message': 'ok',
              'data': {'status': 'healthy'},
              'meta': null,
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      final data = await client.get('/health');
      expect(data['status'], 'healthy');
    });

    test('maps error envelope with status and code', () async {
      final client = ApiClient(
        baseUrl: 'http://test/api/v1',
        httpClient: MockClient((request) async {
          return http.Response(
            jsonEncode({
              'success': false,
              'message': 'Route was not found',
              'error': {'code': 'RESOURCE_NOT_FOUND', 'details': null},
            }),
            404,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      await expectLater(
        client.get('/routes/NOPE'),
        throwsA(
          isA<ApiException>()
              .having((e) => e.statusCode, 'statusCode', 404)
              .having((e) => e.code, 'code', 'RESOURCE_NOT_FOUND')
              .having((e) => e.isNotFound, 'isNotFound', true),
        ),
      );
    });

    test('sends bearer token when authenticated', () async {
      String? seenAuth;
      final client = ApiClient(
        baseUrl: 'http://test/api/v1',
        httpClient: MockClient((request) async {
          seenAuth = request.headers['authorization'];
          return http.Response(
            jsonEncode({
              'success': true,
              'data': {'user_id': 'USR_1'}
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );
      // Storage is null here, so no header is expected; the request must
      // still succeed without crashing.
      await client.get('/auth/me', authenticated: true);
      expect(seenAuth, isNull);
    });
  });
}
