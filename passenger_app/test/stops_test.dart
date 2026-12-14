import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:passenger_app/core/network/api_client.dart';
import 'package:passenger_app/features/stops/stops_screen.dart';
import 'package:passenger_app/shared/models/models.dart';
import 'package:provider/provider.dart';

const _stopListItem = {
  'stop_id': 'STOP_ALPHA',
  'name': 'Alpha',
  'stop_type': 'bus_stand',
  'district': 'Pune',
  'city_or_town': 'Pune',
  'has_coordinates': false,
  'latitude': null,
  'longitude': null,
  'coordinate_status': 'unavailable',
};

const _stopDetail = {
  ..._stopListItem,
  'official_name': 'Alpha',
  'name_en': 'Alpha',
  'name_mr': 'अल्फा',
  'stop_code': 'ALP',
  'taluka': 'Pune City',
  'state': 'Maharashtra',
  'coordinate_source': null,
  'coordinate_verification_status': 'no_sourced_coordinate',
  'aliases': ['Alpha BS'],
  'verification_status': 'official_verified',
  'notes': null,
};

ApiClient _api() => ApiClient(
      baseUrl: 'http://test.invalid/api/v1',
      httpClient: MockClient((request) async {
        final path = request.url.path;
        final dynamic data =
            path.endsWith('/stops/STOP_ALPHA') ? _stopDetail : [_stopListItem];
        return http.Response(
          jsonEncode(
              {'success': true, 'message': 'ok', 'data': data, 'meta': null}),
          200,
          headers: {'content-type': 'application/json'},
        );
      }),
    );

void main() {
  test('StopDetail parses provenance fields and nulls honestly', () {
    final detail = StopDetail.fromJson(_stopDetail);
    expect(detail.stopCode, 'ALP');
    expect(detail.nameMr, 'अल्फा');
    expect(detail.aliases, ['Alpha BS']);
    expect(detail.hasCoordinates, isFalse);
    expect(detail.latitude, isNull);
  });

  testWidgets('Stops list renders and opens detail with the API-gap note',
      (tester) async {
    await tester.pumpWidget(
      Provider<ApiClient>.value(
        value: _api(),
        child: const MaterialApp(home: StopsScreen()),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Alpha'), findsOneWidget);
    expect(find.text('Search stops'), findsOneWidget);

    await tester.tap(find.text('Alpha'));
    await tester.pumpAndSettle();

    expect(find.text('Stop details'), findsOneWidget);
    expect(find.textContaining('अल्फा'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.textContaining('No usable coordinate'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.scrollUntilVisible(
      find.text('Routes serving this stop'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Routes serving this stop'), findsOneWidget);
    expect(find.textContaining('does not expose a routes-by-stop endpoint'),
        findsOneWidget);
  });
}
