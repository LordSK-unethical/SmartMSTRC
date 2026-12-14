import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:passenger_app/core/errors/api_exception.dart';
import 'package:passenger_app/core/network/api_client.dart';
import 'package:passenger_app/core/network/api_repository.dart';
import 'package:passenger_app/shared/models/models.dart';

import '../support/test_support.dart';

/// Serves [body] for every request and records the requests it saw.
ApiRepository repoServing(
  Object body, {
  int status = 200,
  List<http.Request>? seen,
  FakeAuthStorage? storage,
}) {
  final client = MockClient((request) async {
    seen?.add(request);
    return jsonResponse(body, status: status);
  });
  return ApiRepository(ApiClient(baseUrl: testBaseUrl, httpClient: client, storage: storage));
}

void main() {
  group('routes', () {
    test('listRoutes parses the captured routes fixture in backend order', () async {
      final seen = <http.Request>[];
      final repo = repoServing(fixtureJson('routes_list.json')!, seen: seen);
      final routes = await repo.listRoutes(limit: 3);
      expect(routes, hasLength(3));
      expect(routes.first.routeId, 'RTE_AC-S_2C3D29');
      expect(routes.first.title, 'बोरीवली - स्वारगेट');
      expect(routes.first.stopCount, 2);
      expect(routes.first.routeType, 'ac_express');
      expect(seen.single.url.queryParameters, containsPair('limit', '3'));
      expect(seen.single.url.queryParameters.containsKey('search'), isFalse);
    });

    test('getRoute parses the captured detail and encodes the route id', () async {
      final seen = <http.Request>[];
      final repo = repoServing(fixtureJson('route_detail.json')!, seen: seen);
      final route = await repo.getRoute('RTE/A B');
      expect(route.routeId, 'RTE_AC-S_2C3D29');
      expect(seen.single.url.toString(), contains('/routes/RTE%2FA%20B'));
    });

    test('getRouteStops keeps the recorded order and origin/destination flags', () async {
      final repo = repoServing(fixtureJson('route_stops.json')!);
      final stops = await repo.getRouteStops('RTE_AC-S_2C3D29');
      expect(stops.map((s) => s.stopSequence).toList(), [1, 2]);
      expect(stops.first.isOrigin, isTrue);
      expect(stops.last.isDestination, isTrue);
      expect(stops.first.displayName, 'बोरीवली');
    });

    test('a malformed routes payload is reported as an unexpected response', () async {
      final repo = repoServing({'not': 'a list'});
      await expectLater(
        repo.listRoutes(),
        throwsA(isA<ApiException>().having((e) => e.userMessage, 'message', 'Unexpected response from the server.')),
      );
    });
  });

  group('stops', () {
    test('listStops parses the captured stops fixture', () async {
      final stops = await repoServing(fixtureJson('stops_list.json')!).listStops(limit: 5);
      expect(stops, hasLength(5));
      expect(stops.first.stopId, isNotEmpty);
      for (final stop in stops) {
        // Coordinates are only present when the backend considers them usable.
        if (!stop.hasCoordinates) expect(stop.latitude, isNull);
      }
    });

    test('searchStops sends the trimmed query and never searches a blank term', () async {
      final seen = <http.Request>[];
      final repo = repoServing(fixtureJson('stops_search.json')!, seen: seen);
      final stops = await repo.searchStops('  Pune  ', limit: 5);
      expect(stops, hasLength(5));
      expect(seen.single.url.queryParameters['q'], 'Pune');
      expect(await repo.searchStops('   '), isEmpty);
      expect(seen, hasLength(1));
    });

    test('getStop parses the captured detail and keeps coordinate status', () async {
      final stop = await repoServing(fixtureJson('stop_detail.json')!).getStop('STOP_X');
      expect(stop.stopId, isNotEmpty);
      expect(stop.coordinateStatus, isNotNull);
      expect(stop.displayName, isNotEmpty);
    });
  });

  group('journeys', () {
    test('planJourneys sends the backend parameter names (legs, not max_transfers)', () async {
      final seen = <http.Request>[];
      final repo = repoServing(fixtureJson('journeys_direct.json')!, seen: seen);
      await repo.planJourneys(from: ' बोरीवली ', to: 'स्वारगेट', legs: 2, limit: 10);
      final query = seen.single.url.queryParameters;
      expect(query['from'], 'बोरीवली');
      expect(query['to'], 'स्वारगेट');
      expect(query['legs'], '2');
      expect(query['limit'], '10');
      expect(query.containsKey('max_transfers'), isFalse);
    });

    test('planJourneys parses direct and transfer plans from the captured fixture', () async {
      final result = await repoServing(fixtureJson('journeys_direct.json')!)
          .planJourneys(from: 'बोरीवली', to: 'स्वारगेट');
      expect(result.resultCount, 10);
      expect(result.results, hasLength(10));

      final direct = result.results.first;
      expect(direct.isDirect, isTrue);
      expect(direct.transferStop, isNull);
      expect(direct.legs.single.boardingStop.displayName, isNotEmpty);

      final transfer = result.results.firstWhere((p) => !p.isDirect);
      expect(transfer.legCount, 2);
      expect(transfer.legs, hasLength(2));
      final transferStop = transfer.transferStop!;
      expect(transferStop.stopId, transfer.transferStopId);
      expect(transfer.legs.first.destinationStop.stopId, transferStop.stopId);
      expect(transfer.legs.last.boardingStop.stopId, transferStop.stopId);
      expect(transfer.legs.first.routeId, isNot(transfer.legs.last.routeId));
    });

    test('an unknown place surfaces the backend message as the user message', () async {
      final client = MockClient((request) async => http.Response.bytes(
            utf8.encode(fixtureText('error_not_found.json')),
            404,
            headers: const {'content-type': 'application/json'},
          ));
      final repo = ApiRepository(ApiClient(baseUrl: testBaseUrl, httpClient: client));
      await expectLater(
        repo.planJourneys(from: 'No Such Place Xyz', to: 'Pune'),
        throwsA(isA<ApiException>().having((e) => e.userMessage, 'userMessage', contains('No stop matches'))),
      );
    });
  });

  group('fares', () {
    test('listFares filters by place names and keeps the observed amounts', () async {
      final seen = <http.Request>[];
      final repo = repoServing(fixtureJson('fares_filtered.json')!, seen: seen);
      final fares = await repo.listFares(routeId: 'R1', origin: 'NASHIK CBS', destination: 'NANDURBAR');
      final query = seen.single.url.queryParameters;
      expect(query['route_id'], 'R1');
      expect(query['origin'], 'NASHIK CBS');
      expect(query['destination'], 'NANDURBAR');
      expect(query.containsKey('origin_stop_id'), isFalse);
      expect(fares, hasLength(3));
      expect(fares.first.adultFare, isNotNull);
      expect(fares.first.adultFareLabel, contains('.'));
    });

    test('a fare without an amount is labelled as not recorded', () {
      const fare = FareSummary(fareId: 'F1');
      expect(fare.adultFareLabel, 'Fare not recorded');
    });
  });

  group('authentication and tickets', () {
    test('login parses the session and rejects an empty token', () async {
      final repo = repoServing({
        'access_token': 'token-value',
        'token_type': 'bearer',
        'expires_in': 1800,
        'expires_at': '2026-12-15T10:00:00Z',
        'user': {'user_id': 'U1', 'email': 'p@example.com', 'full_name': 'P', 'role': 'passenger', 'status': 'active'},
      });
      final session = await repo.login(email: 'p@example.com', password: 'secret-pass');
      expect(session.accessToken, 'token-value');
      expect(session.user.email, 'p@example.com');
      expect(session.user.role, 'passenger');

      final empty = repoServing({'access_token': '', 'user': {'user_id': 'U1', 'email': 'p@example.com'}});
      await expectLater(
        empty.login(email: 'p@example.com', password: 'secret-pass'),
        throwsA(isA<ApiException>()),
      );
    });

    test('listMyTickets sends the bearer token and returns an empty list honestly', () async {
      final seen = <http.Request>[];
      final storage = FakeAuthStorage(token: 'tok');
      final repo = repoServing(okEnvelope([]), seen: seen, storage: storage);
      expect(await repo.listMyTickets(), isEmpty);
      expect(seen.single.headers['authorization'], 'Bearer tok');
      expect(seen.single.url.path, '/api/v1/tickets/mine');
    });

    test('ticket records keep payment_status not_integrated and never invent a payment', () {
      final ticket = TicketRecord.fromJson({
        'ticket_id': 'T1',
        'passenger_user_id': 'U1',
        'route_id': 'R1',
        'status': 'issued',
        'adult_count': 2,
        'total_fare': 50.0,
        'currency': 'INR',
        'payment_status': 'not_integrated',
      });
      expect(ticket.isIssued, isTrue);
      expect(ticket.paymentStatus, 'not_integrated');
      expect(ticket.fareLabel, 'INR 50.00');
      expect(TicketRecord.fromJson({'ticket_id': 'T2', 'route_id': 'R1', 'status': 'cancelled'}).isIssued, isFalse);
    });

    test('issueTicket posts only the fare id and adult count', () async {
      final seen = <http.Request>[];
      final client = MockClient((request) async {
        seen.add(request);
        return jsonResponse(okEnvelope({
          'ticket_id': 'T9',
          'passenger_user_id': 'U1',
          'route_id': 'R1',
          'status': 'issued',
          'payment_status': 'not_integrated',
        }));
      });
      final repo = ApiRepository(ApiClient(
        baseUrl: testBaseUrl,
        httpClient: client,
        storage: FakeAuthStorage(token: 'tok'),
      ));
      final ticket = await repo.issueTicket(fareId: 'FARE-1');
      expect(ticket.ticketId, 'T9');
      expect(jsonDecode(utf8.decode(seen.single.bodyBytes)), {'fare_id': 'FARE-1', 'adult_count': 1});
    });
  });

  group('districts', () {
    test('listDistricts parses counts and leaves missing ones null', () async {
      final repo = repoServing([
        {'district_id': 'D1', 'district_name': 'Pune', 'msrtc_division': 'Pune Division', 'depot_count': 4},
        {'district_id': 'D2', 'district_name': 'Nashik'},
      ]);
      final districts = await repo.listDistricts();
      expect(districts.first.depotCount, 4);
      expect(districts.first.stopCount, isNull);
      expect(districts.last.division, isNull);
    });
  });
}
