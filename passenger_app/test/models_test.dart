import 'package:flutter_test/flutter_test.dart';
import 'package:passenger_app/shared/models/models.dart';

void main() {
  test('JourneyPlan parses two-leg plan with transfer', () {
    final plan = JourneyPlan.fromJson({
      'leg_count': 2,
      'transfer_stop_id': 'STOP_GAMMA',
      'total_intermediate_stops': 2,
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
          'intermediate_stops': [
            {'stop_sequence': 2, 'stop_id': 'STOP_BETA', 'stop_name': 'Beta'},
          ],
          'observed_service_count': 3,
        },
        {
          'route_id': 'RTE_B',
          'boarding_stop': {'stop_sequence': 1, 'stop_id': 'STOP_GAMMA'},
          'destination_stop': {'stop_sequence': 3, 'stop_id': 'STOP_EPSILON'},
          'intermediate_stops': [],
          'observed_service_count': 0,
        },
      ],
    });

    expect(plan.legCount, 2);
    expect(plan.transferStopId, 'STOP_GAMMA');
    expect(plan.legs, hasLength(2));
    expect(plan.legs.first.intermediateStops.single.stopName, 'Beta');
    expect(plan.legs.last.observedServiceCount, 0);
  });

  test('missing optional fields stay null (no invented values)', () {
    final route = RouteSummary.fromJson({'route_id': 'R1'});
    expect(route.routeDistanceKm, isNull);
    expect(route.stopCount, isNull);
    expect(route.title, contains('Unknown'));
  });

  test('Ticket parses payment status honestly', () {
    final ticket = Ticket.fromJson({
      'ticket_id': 'TKT_1',
      'passenger_user_id': 'USR_1',
      'route_id': 'RTE_A',
      'status': 'issued',
      'adult_count': 2,
      'total_fare': 240.0,
      'currency': 'INR',
      'payment_status': 'not_integrated',
    });
    expect(ticket.paymentStatus, 'not_integrated');
    expect(ticket.totalFare, 240.0);
  });
}
