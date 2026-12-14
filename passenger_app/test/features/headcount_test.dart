import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:passenger_app/core/errors/api_exception.dart';
import 'package:passenger_app/features/journeys/journey_detail_screen.dart';
import 'package:passenger_app/shared/models/models.dart';

import '../support/test_support.dart';

/// A plan whose only leg can be rendered without any network-shaped assumptions.
JourneyPlan testPlan() => const JourneyPlan(
      legCount: 1,
      legs: [
        JourneyLeg(
          routeId: 'RTE-TEST-1',
          routeName: 'Test Route',
          boardingStop: JourneyStop(stopSequence: 1, stopId: 'S1', stopName: 'Alpha'),
          destinationStop: JourneyStop(stopSequence: 2, stopId: 'S2', stopName: 'Beta'),
        ),
      ],
    );

/// Deliberately different from every backend demo record (12/52, 27/52, 47/52):
/// if these numbers appear, they came from the API response, not from the UI.
Map<String, dynamic> customHeadcountEnvelope() => okEnvelope({
      'trip_id': 'DEMO_TRIP_002',
      'route_id': 'RTE-TEST-1',
      'passengers_onboard': 9,
      'vehicle_capacity': 40,
      'occupancy_percentage': 22.5,
      'crowding_level': 'low',
      'updated_at': '2026-12-15T00:00:00Z',
      'source': 'dummy_provider',
      'is_demo': true,
      'demo_note': 'Simulated demonstration data from the dummy provider.',
    });

Map<String, http.Response Function(http.Request)> detailRoutes({
  required http.Response Function(http.Request) preview,
}) =>
    {
      'GET /api/v1/fares': (_) => jsonResponse(okEnvelope([])),
      'GET /api/v1/headcount/demo-preview': preview,
    };

void useTallSurface(WidgetTester tester) {
  tester.view.physicalSize = const Size(1200, 3600);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  group('HeadcountSnapshot model', () {
    test('parses the captured backend demo record', () {
      final envelope = fixtureJson('headcount_trip_002.json')! as Map<String, dynamic>;
      final headcount = HeadcountSnapshot.fromJson(envelope['data'] as Map<String, dynamic>);
      expect(headcount.tripId, 'DEMO_TRIP_002');
      expect(headcount.passengersOnboard, 27);
      expect(headcount.vehicleCapacity, 52);
      expect(headcount.occupancyPercentage, 51.9);
      expect(headcount.crowdingLevel, 'moderate');
      expect(headcount.crowdingLabel, 'Moderate');
      expect(headcount.source, 'dummy_provider');
      expect(headcount.isDemo, isTrue);
      expect(headcount.updatedDateLabel, '2026-12-15');
      expect(headcount.occupancyFraction, closeTo(27 / 52, 0.001));
    });

    test('missing fields stay safe instead of throwing', () {
      final headcount = HeadcountSnapshot.fromJson(const {});
      expect(headcount.tripId, '');
      expect(headcount.vehicleCapacity, 0);
      expect(headcount.occupancyFraction, 0);
      expect(headcount.crowdingLabel, 'Not recorded');
      expect(headcount.isDemo, isFalse);
    });
  });

  group('ApiRepository headcount', () {
    test('preview sends the route id and parses the captured fixture', () async {
      final log = <http.Request>[];
      final state = await buildAppState(
        httpClient: routedBackend({
          'GET /api/v1/headcount/demo-preview': (_) => jsonResponse(fixtureJson('headcount_preview.json')!),
        }, log: log),
      );
      final headcount = await state.repo.getDemoHeadcountPreview('RTE_AC-S_2C3D29');
      expect(headcount.tripId, 'DEMO_TRIP_003');
      expect(headcount.routeId, 'RTE_AC-S_2C3D29');
      expect(headcount.passengersOnboard, 47);
      expect(headcount.isDemo, isTrue);
      expect(log.single.url.queryParameters['route_id'], 'RTE_AC-S_2C3D29');
    });

    test('list parses every demo record from the captured fixture', () async {
      final state = await buildAppState(
        httpClient: routedBackend({
          'GET /api/v1/headcount': (_) => jsonResponse(fixtureJson('headcount_list.json')!),
        }),
      );
      final records = await state.repo.listDemoHeadcounts();
      expect(records.map((r) => r.crowdingLevel).toList(), ['low', 'moderate', 'high']);
      expect(records.every((r) => r.isDemo && r.source == 'dummy_provider'), isTrue);
    });

    test('an unknown demo trip surfaces the backend 404', () async {
      final state = await buildAppState(
        httpClient: MockClient((request) async => jsonResponse(
              errorEnvelope('RESOURCE_NOT_FOUND', "Demo trip 'DEMO_TRIP_999' was not found."),
              status: 404,
            )),
      );
      await expectLater(
        state.repo.getDemoHeadcount('DEMO_TRIP_999'),
        throwsA(isA<ApiException>()
            .having((e) => e.code, 'code', 'RESOURCE_NOT_FOUND')
            .having((e) => e.isNotFound, 'isNotFound', isTrue)),
      );
    });
  });

  group('Journey details headcount card', () {
    testWidgets('shows the API values with an unmistakable DEMO label', (tester) async {
      useTallSurface(tester);
      final state = await buildAppState(
        httpClient: routedBackend(detailRoutes(preview: (_) => jsonResponse(customHeadcountEnvelope()))),
      );
      await tester.pumpWidget(withAppProviders(
        state,
        const JourneyDetailScreen(from: 'Alpha', to: 'Beta', plan: JourneyPlan(legCount: 1, legs: [
          JourneyLeg(
            routeId: 'RTE-TEST-1',
            routeName: 'Test Route',
            boardingStop: JourneyStop(stopSequence: 1, stopId: 'S1', stopName: 'Alpha'),
            destinationStop: JourneyStop(stopSequence: 2, stopId: 'S2', stopName: 'Beta'),
          ),
        ])),
      ));
      await tester.pumpAndSettle();

      expect(find.text('DEMO'), findsOneWidget);
      expect(find.text('Demo preview for this route'), findsOneWidget);
      expect(find.text('9'), findsOneWidget);
      expect(find.text('40'), findsOneWidget);
      expect(find.text('22.5%'), findsOneWidget);
      expect(find.text('Low'), findsOneWidget);
      expect(find.text('2026-12-15'), findsOneWidget);
      expect(find.textContaining('not seat availability'), findsOneWidget);
      expect(find.textContaining('simulated data, not a real bus'), findsOneWidget);
    });

    testWidgets('a headcount failure shows retry and the journey stays usable', (tester) async {
      useTallSurface(tester);
      var previewCalls = 0;
      final state = await buildAppState(
        httpClient: routedBackend(detailRoutes(
          preview: (_) {
            previewCalls++;
            if (previewCalls == 1) {
              return jsonResponse(errorEnvelope('SERVICE_UNAVAILABLE', 'Down'), status: 503);
            }
            return jsonResponse(customHeadcountEnvelope());
          },
        )),
      );
      await tester.pumpWidget(withAppProviders(
        state,
        const JourneyDetailScreen(from: 'Alpha', to: 'Beta', plan: JourneyPlan(legCount: 1, legs: [
          JourneyLeg(
            routeId: 'RTE-TEST-1',
            routeName: 'Test Route',
            boardingStop: JourneyStop(stopSequence: 1, stopId: 'S1', stopName: 'Alpha'),
            destinationStop: JourneyStop(stopSequence: 2, stopId: 'S2', stopName: 'Beta'),
          ),
        ])),
      ));
      await tester.pumpAndSettle();

      expect(find.text('Headcount preview unavailable'), findsOneWidget);
      expect(find.text('Retry'), findsWidgets);
      // The rest of the journey screen is unaffected by the headcount failure.
      expect(find.text('Test Route'), findsOneWidget);
      expect(find.text('Alpha'), findsWidgets);
      expect(find.text('Departure time'), findsOneWidget);

      await tester.tap(find.text('Retry').first);
      await tester.pumpAndSettle();
      expect(previewCalls, 2);
      expect(find.text('DEMO'), findsOneWidget);
      expect(find.text('22.5%'), findsOneWidget);
    });
  });
}
