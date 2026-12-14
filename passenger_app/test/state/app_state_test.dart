import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:passenger_app/app/app_state.dart';
import 'package:passenger_app/core/config/app_config.dart';
import 'package:passenger_app/core/errors/api_exception.dart';

import '../support/test_support.dart';

void main() {
  group('restoreSession', () {
    test('no stored token means signed out and no network call', () async {
      final log = <http.Request>[];
      final state = await buildAppState(httpClient: routedBackend({}, log: log));
      await state.restoreSession();
      expect(state.signedIn, isFalse);
      expect(state.sessionReady, isTrue);
      expect(log, isEmpty);
    });

    test('a valid token refreshes the cached user from /auth/me', () async {
      final storage = FakeAuthStorage(token: 'tok', user: {...passengerUser, 'full_name': 'Old Name'});
      final state = await buildAppState(
        httpClient: routedBackend({'GET /api/v1/auth/me': meOk}),
        storage: storage,
      );
      await state.restoreSession();
      expect(state.signedIn, isTrue);
      expect(state.profile.name, 'Asha Patil');
      expect(storage.saveCount, 1);
    });

    test('a 401 from /auth/me ends the session and clears storage', () async {
      final storage = FakeAuthStorage(token: 'expired', user: passengerUser);
      final state = await buildAppState(
        httpClient: routedBackend({'GET /api/v1/auth/me': unauthorizedResponse}),
        storage: storage,
      );
      await state.restoreSession();
      expect(state.signedIn, isFalse);
      expect(storage.token, isNull);
    });

    test('a network failure keeps the cached user so the app works offline', () async {
      final storage = FakeAuthStorage(token: 'tok', user: passengerUser);
      final client = MockClient((request) async {
        throw http.ClientException('offline', request.url);
      });
      final state = await buildAppState(httpClient: client, storage: storage);
      await state.restoreSession();
      expect(state.signedIn, isTrue);
      expect(storage.token, 'tok');
    });
  });

  group('session expiry', () {
    test('a 401 on any authenticated call signs the passenger out', () async {
      final storage = FakeAuthStorage(token: 'tok', user: passengerUser);
      final state = await buildAppState(
        httpClient: routedBackend({
          'GET /api/v1/auth/me': meOk,
          'GET /api/v1/tickets/mine': unauthorizedResponse,
        }),
        storage: storage,
      );
      await state.restoreSession();
      expect(state.signedIn, isTrue);

      await expectLater(state.repo.listMyTickets(), throwsA(isA<ApiException>()));
      expect(state.signedIn, isFalse);
      await Future<void>.delayed(Duration.zero);
      expect(storage.token, isNull);
    });
  });

  group('sign in and out', () {
    test('signIn stores the token and user and exposes the signed-in passenger', () async {
      final storage = FakeAuthStorage();
      final log = <http.Request>[];
      final state = await buildAppState(
        httpClient: routedBackend({
          'POST /api/v1/auth/login': (_) => jsonResponse(okEnvelope({
                'access_token': 'new-token',
                'token_type': 'bearer',
                'expires_in': 1800,
                'expires_at': '2026-12-15T10:00:00Z',
                'user': passengerUser,
              })),
        }, log: log),
        storage: storage,
      );
      await state.signIn(email: ' passenger@example.com ', password: 'correct-horse');
      expect(state.signedIn, isTrue);
      expect(storage.token, 'new-token');
      expect(jsonDecode(utf8.decode(log.single.bodyBytes))['email'], 'passenger@example.com');
    });

    test('a wrong password is reported without signing in', () async {
      final state = await buildAppState(
        httpClient: routedBackend({
          'POST /api/v1/auth/login': (_) => jsonResponse(
                errorEnvelope('UNAUTHORIZED', 'Invalid credentials.'),
                status: 401,
              ),
        }),
      );
      await expectLater(
        state.signIn(email: 'passenger@example.com', password: 'wrong-password'),
        throwsA(isA<ApiException>()),
      );
      expect(state.signedIn, isFalse);
    });

    test('signOut clears the session even when the logout call fails', () async {
      final storage = FakeAuthStorage(token: 'tok', user: passengerUser);
      final state = await buildAppState(
        httpClient: routedBackend({
          'GET /api/v1/auth/me': meOk,
          'POST /api/v1/auth/logout': (_) => jsonResponse(
                errorEnvelope('SERVICE_UNAVAILABLE', 'Down'),
                status: 503,
              ),
        }),
        storage: storage,
      );
      await state.restoreSession();
      await state.signOut();
      expect(state.signedIn, isFalse);
      expect(storage.token, isNull);
    });
  });

  group('profile and password', () {
    test('updateProfile sends only full_name and phone to PATCH /auth/me', () async {
      final log = <http.Request>[];
      final storage = FakeAuthStorage(token: 'tok', user: passengerUser);
      final state = await buildAppState(
        httpClient: routedBackend({
          'GET /api/v1/auth/me': meOk,
          'PATCH /api/v1/auth/me': (_) => jsonResponse(okEnvelope({
                ...passengerUser,
                'full_name': 'Asha R. Patil',
                'phone': '9000000000',
              })),
        }, log: log),
        storage: storage,
      );
      await state.restoreSession();
      await state.updateProfile(const UserProfile(name: ' Asha R. Patil ', email: 'ignored@example.com', phone: '9000000000'));
      final patch = log.lastWhere((r) => r.method == 'PATCH');
      expect(jsonDecode(utf8.decode(patch.bodyBytes)), {'full_name': 'Asha R. Patil', 'phone': '9000000000'});
      expect(state.profile.name, 'Asha R. Patil');
      expect(state.profile.email, passengerUser['email']);
    });

    test('updateProfile and changePassword require a signed-in passenger', () async {
      final state = await buildAppState(httpClient: routedBackend({}));
      await expectLater(
        state.updateProfile(const UserProfile(name: 'X', email: '', phone: '')),
        throwsA(isA<ApiException>().having((e) => e.isUnauthorized, 'unauthorized', isTrue)),
      );
      await expectLater(
        state.changePassword(currentPassword: 'old-password', newPassword: 'new-password'),
        throwsA(isA<ApiException>()),
      );
    });

    test('changePassword posts the two passwords to the change-password endpoint', () async {
      final log = <http.Request>[];
      final storage = FakeAuthStorage(token: 'tok', user: passengerUser);
      final state = await buildAppState(
        httpClient: routedBackend({
          'GET /api/v1/auth/me': meOk,
          'POST /api/v1/auth/change-password': (_) => jsonResponse(okEnvelope(null)),
        }, log: log),
        storage: storage,
      );
      await state.restoreSession();
      await state.changePassword(currentPassword: 'old-password', newPassword: 'new-password');
      final post = log.lastWhere((r) => r.url.path.endsWith('change-password'));
      expect(jsonDecode(utf8.decode(post.bodyBytes)), {
        'current_password': 'old-password',
        'new_password': 'new-password',
      });
    });
  });

  group('backend address', () {
    test('a staging build cannot change the backend address at runtime', () async {
      final state = await buildAppState(
        httpClient: routedBackend({}),
        config: const ApiConfig(
          environment: AppEnvironment.staging,
          baseUrl: 'https://api.staging.example.org/api/v1',
        ),
      );
      expect(state.canEditBaseUrl, isFalse);
      await expectLater(
        state.setApiBaseUrl('http://10.0.2.2:8000/api/v1'),
        throwsA(isA<ApiException>()),
      );
      expect(state.apiBaseUrl, 'https://api.staging.example.org/api/v1');
    });

    test('a development build validates and saves the address', () async {
      final state = await buildAppState(httpClient: routedBackend({}));
      await state.setApiBaseUrl('  http://192.168.1.44:8000/api/v1/  ');
      expect(state.apiBaseUrl, 'http://192.168.1.44:8000/api/v1');
      expect(state.prefs.apiBaseUrl, state.apiBaseUrl);
      await expectLater(state.setApiBaseUrl('not a url'), throwsA(isA<ApiException>()));
      expect(state.apiBaseUrl, 'http://192.168.1.44:8000/api/v1');
    });
  });
}
