import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:passenger_app/core/errors/api_exception.dart';
import 'package:passenger_app/core/network/api_client.dart';
import 'package:passenger_app/core/network/api_repository.dart';
import 'package:passenger_app/shared/models/models.dart';

import '../support/test_support.dart';

/// Responses captured from the running local backend on the Postgres provider
/// (see test/fixtures/backend). The access token in login_response.json is redacted.
void main() {
  group('captured authentication responses', () {
    test('login response parses the session, user and expiry', () {
      final envelope = fixtureJson('login_response.json')! as Map<String, dynamic>;
      final session = AuthSession.fromJson(envelope['data'] as Map<String, dynamic>);
      expect(session.accessToken, 'REDACTED-FIXTURE-TOKEN');
      expect(session.tokenType, 'bearer');
      expect(session.expiresIn, 1800);
      expect(session.user.email, 'integration.passenger@example.com');
      expect(session.user.role, 'passenger');
      expect(session.user.status, 'active');
    });

    test('GET /auth/me parses the passenger profile', () async {
      final repo = ApiRepository(ApiClient(
        baseUrl: testBaseUrl,
        httpClient: MockClient((request) async => jsonResponse(fixtureJson('auth_me.json')!)),
        storage: FakeAuthStorage(token: 'token'),
      ));
      final user = await repo.me();
      expect(user.email, 'integration.passenger@example.com');
      expect(user.fullName, 'Integration Passenger');
      expect(user.phone, '9123456780');
    });

    test('a wrong password maps to 401 and never ends a session', () async {
      var unauthorized = 0;
      final client = MockClient((request) async => http.Response.bytes(
            fixtureText('error_login_wrong_password.json').codeUnits,
            401,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client)..onUnauthorized = () => unauthorized++;
      final repo = ApiRepository(api);
      await expectLater(
        repo.login(email: 'integration.passenger@example.com', password: 'not-the-password'),
        throwsA(isA<ApiException>().having((e) => e.statusCode, 'status', 401)),
      );
      expect(unauthorized, 0);
    });

    test('a missing or invalid bearer token maps to 401 with the backend envelope', () async {
      final client = MockClient((request) async => http.Response.bytes(
            fixtureText('error_unauthenticated.json').codeUnits,
            401,
            headers: const {'content-type': 'application/json'},
          ));
      final api = ApiClient(baseUrl: testBaseUrl, httpClient: client, storage: FakeAuthStorage(token: 'x'));
      await expectLater(
        ApiRepository(api).listMyTickets(),
        throwsA(isA<ApiException>().having((e) => e.code, 'code', 'UNAUTHORIZED')),
      );
    });
  });

  group('captured ticket lifecycle', () {
    test('an issued ticket is priced from the observed fare for two adults and takes no payment', () {
      final envelope = fixtureJson('ticket_issued.json')! as Map<String, dynamic>;
      final ticket = TicketRecord.fromJson(envelope['data'] as Map<String, dynamic>);
      expect(ticket.ticketId, isNotEmpty);
      expect(ticket.status, 'issued');
      expect(ticket.isIssued, isTrue);
      expect(ticket.adultCount, 2);
      expect(ticket.totalFare, 1160.0);
      expect(ticket.currency, 'INR');
      expect(ticket.fareLabel, 'INR 1160.00');
      expect(ticket.paymentStatus, 'not_integrated');
      expect(ticket.fareId, isNotEmpty);
    });

    test('the ticket list contains the issued record', () async {
      final repo = ApiRepository(ApiClient(
        baseUrl: testBaseUrl,
        httpClient: MockClient((request) async => jsonResponse(fixtureJson('tickets_mine.json')!)),
        storage: FakeAuthStorage(token: 'token'),
      ));
      final tickets = await repo.listMyTickets();
      expect(tickets, hasLength(1));
      expect(tickets.single.isIssued, isTrue);
    });

    test('a cancelled record is no longer upcoming', () {
      final envelope = fixtureJson('ticket_cancelled.json')! as Map<String, dynamic>;
      final ticket = TicketRecord.fromJson(envelope['data'] as Map<String, dynamic>);
      expect(ticket.status, 'cancelled');
      expect(ticket.isIssued, isFalse);
    });
  });

  group('fixtures are safe to commit', () {
    test('no fixture contains a JWT-shaped token or a password used in the capture', () {
      final directory = Directory('test/fixtures/backend');
      final jwt = RegExp(r'eyJ[A-Za-z0-9_-]{10,}');
      for (final file in directory.listSync().whereType<File>()) {
        final text = file.readAsStringSync();
        expect(jwt.hasMatch(text), isFalse, reason: '${file.path} looks like it contains a token');
        expect(text, isNot(contains('PassengerTest123')), reason: file.path);
        expect(text, isNot(contains('WRONG-PASSWORD-1')), reason: file.path);
      }
    });
  });
}
