import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:passenger_app/features/journeys/journey_results_screen.dart';
import 'package:passenger_app/shared/models/models.dart';
import 'package:passenger_app/shared/widgets/common_widgets.dart';

void main() {
  testWidgets('EmptyView and ErrorView render with retry', (tester) async {
    var retried = false;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ErrorView(
              message: 'Backend unreachable', onRetry: () => retried = true),
        ),
      ),
    );
    expect(find.text('Backend unreachable'), findsOneWidget);
    await tester.tap(find.text('Retry'));
    expect(retried, isTrue);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
            body: EmptyView(title: 'No journeys', message: 'Try another pair')),
      ),
    );
    expect(find.text('No journeys'), findsOneWidget);
  });

  testWidgets('JourneyPlanCard renders both legs and transfer', (tester) async {
    final plan = JourneyPlan.fromJson({
      'leg_count': 2,
      'transfer_stop_id': 'STOP_GAMMA',
      'legs': [
        {
          'route_id': 'RTE_A',
          'route_name': 'Alpha - Gamma',
          'boarding_stop': {
            'stop_sequence': 1,
            'stop_id': 'STOP_ALPHA',
            'stop_name': 'Alpha'
          },
          'destination_stop': {
            'stop_sequence': 3,
            'stop_id': 'STOP_GAMMA',
            'stop_name': 'Gamma'
          },
          'intermediate_stops': [],
          'observed_service_count': 2,
        },
        {
          'route_id': 'RTE_B',
          'boarding_stop': {
            'stop_sequence': 1,
            'stop_id': 'STOP_GAMMA',
            'stop_name': 'Gamma'
          },
          'destination_stop': {
            'stop_sequence': 2,
            'stop_id': 'STOP_EPSILON',
            'stop_name': 'Epsilon'
          },
          'intermediate_stops': [],
          'observed_service_count': 0,
        },
      ],
    });

    await tester.pumpWidget(
      MaterialApp(home: Scaffold(body: JourneyPlanCard(plan: plan))),
    );
    expect(find.text('One transfer'), findsOneWidget);
    expect(find.text('Alpha - Gamma'), findsOneWidget);
    expect(find.textContaining('Change at Gamma'), findsOneWidget);
    expect(find.textContaining('2 observed service(s)'), findsOneWidget);
    expect(
        find.textContaining('No observed services recorded'), findsOneWidget);
  });
}
