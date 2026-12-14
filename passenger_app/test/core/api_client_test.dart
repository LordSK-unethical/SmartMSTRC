import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:passenger_app/core/errors/api_exception.dart';
import 'package:passenger_app/core/network/api_client.dart';

import '../support/test_support.dart';

void main() {
  group('request construction', () {
    test('public calls send no Authorization header and unwrap the envelope', () async {
      late http.Request seen;
      final client = MockClient((request) async {
        seen = request;
        return jsonResponse(okEnvelope([]));
      });
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      final data = await api.get('/routes', query: {'limit': '5', 'search': null, 'page': ''});
      expect(data, isEmpty);
      expect(seen.headers.containsKey('authorization'), isFalse);
      expect(seen.headers['accept'], 'application/json');
      expect(seen.url.toString(), '$testBaseUrl/routes?limit=5');
    });

    test('authenticated calls send the stored bearer token', () async {
      late http.Request seen;
      final storage = FakeAuthStorage(token: 'tok-123');
      final client = MockClient((request) async {
        seen = request;
        return jsonResponse(okEnvelope({'ok': true}));
      });
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client, storage: storage);
      await api.get('/auth/me', authenticated: true);
      expect(seen.headers['authorization'], 'Bearer tok-123');
    });

    test('authenticated calls without a stored token fail before any request is sent', () async {
      var requests = 0;
      final client = MockClient((request) async {
        requests++;
        return jsonResponse(okEnvelope({}));
      });
      final api = ApiClient(
        baseUrl: testBaseUrl,
        httpClient: client,
        storage: FakeAuthStorage(),
      );
      await expectLater(
        api.get('/auth/me', authenticated: true),
        throwsA(isA<ApiException>().having((e) => e.statusCode, 'status', 401)),
      );
      expect(requests, 0);
    });

    test('a call without a stored token never reaches the server', () async {
      var requests = 0;
      final client = MockClient((request) async {
        requests++;
        return jsonResponse(okEnvelope({}));
      });
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client, storage: FakeAuthStorage());
      await expectLater(api.get('/auth/me', authenticated: true), throwsA(isA<ApiException>()));
      expect(requests, 0);
    });

    test('JSON bodies are sent as UTF-8 with an explicit charset', () async {
      late http.Request seen;
      final client = MockClient((request) async {
        seen = request;
        return jsonResponse(okEnvelope({}));
      });
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      await api.post('/auth/login', body: {'email': 'a@example.com', 'password': 'पासवर्ड1'});
      expect(seen.headers['content-type'], 'application/json; charset=utf-8');
      expect(utf8.decode(seen.bodyBytes), contains('पासवर्ड1'));
    });

    test('a base URL with a trailing slash does not produce a double slash', () async {
      late Uri seen;
      final client = MockClient((request) async {
        seen = request.url;
        return jsonResponse(okEnvelope([]));
      });
      final api = ApiClient(baseUrl: '$testBaseUrl/', httpClient: client);
      await api.get('/stops');
      expect(seen.path, '/api/v1/stops');
    });

    test('an unusable base URL is reported as a configuration problem', () {
      final api = ApiClient(baseUrl: '', httpClient: MockClient((r) async => jsonResponse(okEnvelope([]))));
      expect(() => api.uriFor('/routes'), throwsA(isA<ApiException>()));
    });
  });

  group('response decoding', () {
    test('Marathi text is decoded as UTF-8 even without a charset in the response', () async {
      final client = MockClient((request) async {
        return http.Response.bytes(
          utf8.encode(jsonEncode(okEnvelope({'route_name': 'बोरीवली - स्वारगेट'}))),
          200,
          headers: const {'content-type': 'application/json'},
        );
      });
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      final data = (await api.get('/routes/x')) as Map<String, dynamic>;
      expect(data['route_name'], 'बोरीवली - स्वारगेट');
    });

    test('a malformed JSON success body becomes an ApiException', () async {
      final client = MockClient((request) async => http.Response('<html>proxy</html>', 200));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      await expectLater(api.get('/routes'), throwsA(isA<ApiException>()));
    });

    test('an HTTP 200 envelope with success=false is an error', () async {
      final client = MockClient((request) async => jsonResponse({
            'success': false,
            'message': 'Nope.',
            'error': {'code': 'CONFLICT', 'details': null},
          }));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      await expectLater(
        api.get('/routes'),
        throwsA(isA<ApiException>().having((e) => e.code, 'code', 'CONFLICT')),
      );
    });
  });

  group('error mapping', () {
    test('a 404 keeps the safe backend message and error code', () async {
      final client = MockClient((request) async => http.Response.bytes(
            utf8.encode(fixtureText('error_not_found.json')),
            404,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      try {
        await api.get('/journeys', query: {'from': 'No Such Place Xyz', 'to': 'Pune'});
        fail('expected ApiException');
      } on ApiException catch (e) {
        expect(e.statusCode, 404);
        expect(e.code, 'RESOURCE_NOT_FOUND');
        expect(e.isNotFound, isTrue);
        expect(e.userMessage, "No stop matches the origin 'No Such Place Xyz'.");
      }
    });

    test('a 422 validation response keeps a safe generic message', () async {
      final client = MockClient((request) async => http.Response.bytes(
            utf8.encode(fixtureText('error_validation.json')),
            422,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      await expectLater(
        api.get('/journeys', query: {'from': '', 'to': 'Pune'}),
        throwsA(isA<ApiException>()
            .having((e) => e.code, 'code', 'VALIDATION_ERROR')
            .having((e) => e.userMessage, 'userMessage', 'Request validation failed')),
      );
    });

    test('server errors never expose backend details', () async {
      final client = MockClient((request) async => http.Response(
            jsonEncode(errorEnvelope('INTERNAL', 'Traceback: secret detail')),
            500,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      try {
        await api.get('/routes');
        fail('expected ApiException');
      } on ApiException catch (e) {
        expect(e.isServerError, isTrue);
        expect(e.userMessage, isNot(contains('Traceback')));
        expect(e.userMessage, isNot(contains('secret')));
      }
    });

    test('503 from the mock data service is shown as unavailable, not as a crash', () async {
      final client = MockClient((request) async => http.Response(
            jsonEncode(errorEnvelope('SERVICE_UNAVAILABLE', 'Requires PostgreSQL provider.')),
            503,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(
        baseUrl: testBaseUrl,
        httpClient: client,
        storage: FakeAuthStorage(token: 'tok'),
      );
      await expectLater(
        api.get('/tickets/mine', authenticated: true),
        throwsA(isA<ApiException>().having((e) => e.isUnavailable, 'isUnavailable', isTrue)),
      );
    });

    test('a 401 on an authenticated call triggers onUnauthorized', () async {
      var unauthorized = 0;
      final client = MockClient((request) async => http.Response(
            jsonEncode(errorEnvelope('UNAUTHORIZED', 'Authentication token is invalid.')),
            401,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(
        baseUrl: testBaseUrl,
        httpClient: client,
        storage: FakeAuthStorage(token: 'expired'),
      )..onUnauthorized = () => unauthorized++;
      await expectLater(api.get('/auth/me', authenticated: true), throwsA(isA<ApiException>()));
      expect(unauthorized, 1);
    });

    test('a 401 on a public call (wrong password) does not end the session', () async {
      var unauthorized = 0;
      final client = MockClient((request) async => http.Response(
            jsonEncode(errorEnvelope('UNAUTHORIZED', 'Invalid credentials.')),
            401,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client)..onUnauthorized = () => unauthorized++;
      await expectLater(
        api.post('/auth/login', body: {'email': 'a@example.com', 'password': 'wrong-password'}),
        throwsA(isA<ApiException>()),
      );
      expect(unauthorized, 0);
    });
  });

  group('transport failures', () {
    test('a connection failure becomes a network ApiException', () async {
      final client = MockClient((request) async {
        throw http.ClientException('Connection refused', request.url);
      });
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      try {
        await api.get('/routes');
        fail('expected ApiException');
      } on ApiException catch (e) {
        expect(e.isNetwork, isTrue);
        expect(e.userMessage, contains('Cannot reach the server'));
      }
    });

    test('an unexpected transport exception is contained as a network error', () async {
      final client = MockClient((request) async {
        throw const TlsLikeException('handshake failed');
      });
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client);
      await expectLater(
        api.get('/routes'),
        throwsA(isA<ApiException>().having((e) => e.isNetwork, 'isNetwork', isTrue)),
      );
    });

    test('a slow server is cut off by the request timeout', () async {
      final client = MockClient((request) async {
        await Future<void>.delayed(const Duration(milliseconds: 300));
        return jsonResponse(okEnvelope([]));
      });
      final api = ApiClient(
        baseUrl: testBaseUrl,
        httpClient: client,
        timeout: const Duration(milliseconds: 40),
      );
      await expectLater(
        api.get('/routes'),
        throwsA(isA<ApiException>().having((e) => e.isNetwork, 'isNetwork', isTrue)),
      );
    });
  });
}

class TlsLikeException implements Exception {
  const TlsLikeException(this.message);
  final String message;
}
