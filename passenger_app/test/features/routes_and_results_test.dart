import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';

import 'package:passenger_app/features/journeys/journey_results_screen.dart';
import 'package:passenger_app/features/routes/routes_screen.dart';

import '../support/test_support.dart';

Finder cardText(String text) => find.descendant(of: find.byType(Card), matching: find.text(text));

void main() {
  testWidgets('routes show a retryable error, then the backend results', (tester) async {
    var calls = 0;
    final client = MockClient((request) async {
      calls++;
      if (calls == 1) {
        return jsonResponse(errorEnvelope('SERVICE_UNAVAILABLE', 'Down'), status: 500);
      }
      return jsonResponse(fixtureJson('routes_list.json')!);
    });
    final state = await buildAppState(httpClient: client);

    await tester.pumpWidget(withAppProviders(state, const RoutesScreen()));
    await tester.pumpAndSettle();
    expect(find.text('The server could not complete this request. Please try again.'), findsOneWidget);

    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();
    expect(find.text('बोरीवली - स्वारगेट'), findsOneWidget);
    expect(calls, 2);
  });

  testWidgets('an empty backend result shows the empty state', (tester) async {
    final state = await buildAppState(
      httpClient: MockClient((request) async => jsonResponse(okEnvelope([]))),
    );
    await tester.pumpWidget(withAppProviders(state, const RoutesScreen()));
    await tester.pumpAndSettle();
    expect(find.text('No routes found'), findsOneWidget);
  });

  testWidgets('journey options show direct and transfer plans and filter them', (tester) async {
    final state = await buildAppState(
      httpClient: routedBackend({
        'GET /api/v1/journeys': (_) => jsonResponse(fixtureJson('journeys_direct.json')!),
      }),
    );
    await tester.pumpWidget(withAppProviders(
      state,
      const JourneyResultsScreen(from: 'बोरीवली', to: 'स्वारगेट'),
    ));
    await tester.pumpAndSettle();

    expect(cardText('Direct journey'), findsWidgets);
    expect(cardText('1 transfer'), findsNothing, reason: 'the transfer plans are below the first screenful');

    await tester.tap(find.widgetWithText(ChoiceChip, '1 transfer'));
    await tester.pumpAndSettle();
    expect(cardText('1 transfer'), findsWidgets);
    expect(cardText('Direct journey'), findsNothing);

    await tester.tap(find.widgetWithText(ChoiceChip, 'Direct'));
    await tester.pumpAndSettle();
    expect(cardText('1 transfer'), findsNothing);
    expect(cardText('Direct journey'), findsWidgets);
  });

  testWidgets('a pair with no journey shows the backend note', (tester) async {
    final state = await buildAppState(
      httpClient: MockClient((request) async => jsonResponse(okEnvelope({
            'from': 'A',
            'to': 'B',
            'limit': 10,
            'max_legs': 2,
            'result_count': 0,
            'results': [],
            'note': 'No direct or one-transfer journey was found in the available dataset.',
          }))),
    );
    await tester.pumpWidget(withAppProviders(state, const JourneyResultsScreen(from: 'A', to: 'B')));
    await tester.pumpAndSettle();
    expect(find.text('No journey found'), findsOneWidget);
    expect(find.text('No direct or one-transfer journey was found in the available dataset.'), findsOneWidget);
  });

  testWidgets('an unknown place shows the backend message and allows a retry', (tester) async {
    final state = await buildAppState(
      httpClient: MockClient((request) async => jsonResponse(
            errorEnvelope('RESOURCE_NOT_FOUND', "No stop matches the origin 'Nowhere'."),
            status: 404,
          )),
    );
    await tester.pumpWidget(withAppProviders(state, const JourneyResultsScreen(from: 'Nowhere', to: 'Pune')));
    await tester.pumpAndSettle();
    expect(find.text("No stop matches the origin 'Nowhere'."), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
  });
}
