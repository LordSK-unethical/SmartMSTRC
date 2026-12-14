import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:passenger_app/features/journeys/location_picker_screen.dart';
import 'package:passenger_app/features/tickets/tickets_screen.dart';
import 'package:passenger_app/shared/models/models.dart';

import '../support/test_support.dart';

void main() {
  testWidgets('guests see a sign-in prompt, no ticket records and no requests', (tester) async {
    var requests = 0;
    final state = await buildAppState(
      httpClient: MockClient((request) async {
        requests++;
        return jsonResponse(okEnvelope([]));
      }),
    );
    await tester.pumpWidget(withAppProviders(state, const TicketsScreen()));
    await tester.pumpAndSettle();

    expect(find.text('Sign in'), findsOneWidget);
    expect(find.text('Sign in to view tickets'), findsOneWidget);
    expect(find.text('Upcoming'), findsOneWidget);
    expect(find.text('Past'), findsOneWidget);
    expect(requests, 0);
  });

  testWidgets('signed-in passengers load only their backend ticket records', (tester) async {
    final log = <http.Request>[];
    final storage = FakeAuthStorage(token: 'tok', user: passengerUser);
    final state = await buildAppState(
      httpClient: routedBackend({
        'GET /api/v1/auth/me': meOk,
        'GET /api/v1/tickets/mine': (_) => jsonResponse(okEnvelope([])),
      }, log: log),
      storage: storage,
    );
    await state.restoreSession();
    await tester.pumpWidget(withAppProviders(state, const TicketsScreen()));
    await tester.pumpAndSettle();

    expect(find.text('No upcoming tickets'), findsOneWidget);
    final ticketRequest = log.lastWhere((r) => r.url.path.endsWith('/tickets/mine'));
    expect(ticketRequest.headers['authorization'], 'Bearer tok');
  });

  testWidgets('issuing a ticket record reloads an already-open Tickets tab', (tester) async {
    var ticketLoads = 0;
    final storage = FakeAuthStorage(token: 'tok', user: passengerUser);
    final state = await buildAppState(
      httpClient: routedBackend({
        'GET /api/v1/auth/me': meOk,
        'GET /api/v1/tickets/mine': (_) {
          ticketLoads++;
          return jsonResponse(okEnvelope([]));
        },
      }),
      storage: storage,
    );
    await state.restoreSession();
    await tester.pumpWidget(withAppProviders(state, const TicketsScreen()));
    await tester.pumpAndSettle();
    expect(ticketLoads, 1);

    // The journey details screen calls this after creating a record.
    state.markTicketsChanged();
    await tester.pumpAndSettle();
    expect(ticketLoads, 2);
    expect(find.text('No upcoming tickets'), findsOneWidget);
  });

  testWidgets('the picker suggests backend stops and returns the chosen stop', (tester) async {
    final stops = (fixtureJson('stops_list.json')! as Map<String, dynamic>)['data'] as List<dynamic>;
    final state = await buildAppState(
      httpClient: routedBackend({
        'GET /api/v1/stops': (_) => jsonResponse(fixtureJson('stops_list.json')!),
      }),
    );
    StopSummary? picked;
    await tester.pumpWidget(withAppProviders(
      state,
      Builder(
        builder: (context) => Scaffold(
          body: Center(
            child: ElevatedButton(
              onPressed: () async {
                picked = await Navigator.of(context).push<StopSummary>(
                  MaterialPageRoute(builder: (_) => const LocationPickerScreen(title: 'Select origin')),
                );
              },
              child: const Text('open'),
            ),
          ),
        ),
      ),
    ));
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();

    expect(find.text('Suggested stops'), findsOneWidget);
    final first = StopSummary.fromJson(stops.first as Map<String, dynamic>);
    await tester.tap(find.text(first.displayName).first);
    await tester.pumpAndSettle();
    expect(picked?.stopId, first.stopId);
  });

  testWidgets('typing waits briefly, searches the backend and offers a retry on failure', (tester) async {
    var searches = 0;
    final state = await buildAppState(
      httpClient: routedBackend({
        'GET /api/v1/stops': (_) => jsonResponse(fixtureJson('stops_list.json')!),
        'GET /api/v1/stops/search': (_) {
          searches++;
          return jsonResponse(errorEnvelope('SERVICE_UNAVAILABLE', 'Down'), status: 503);
        },
      }),
    );
    await tester.pumpWidget(withAppProviders(state, const LocationPickerScreen(title: 'Select origin')));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField), 'Pune');
    await tester.pump(const Duration(milliseconds: 100));
    expect(searches, 0);

    await tester.pump(const Duration(milliseconds: 300));
    await tester.pumpAndSettle();
    expect(searches, 1);
    expect(find.text('This information is not available from the current data service.'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
  });
}
