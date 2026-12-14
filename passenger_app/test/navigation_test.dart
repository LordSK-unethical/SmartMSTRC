import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:passenger_app/app/app_state.dart';
import 'package:passenger_app/features/shell/main_shell.dart';

import 'support/test_support.dart';

Future<AppState> shellState({List<http.Request>? log}) => buildAppState(
      httpClient: routedBackend({
        'GET /api/v1/routes': (_) => jsonResponse(fixtureJson('routes_list.json')!),
        'GET /api/v1/stops': (_) => jsonResponse(fixtureJson('stops_list.json')!),
      }, log: log),
    );

Widget shellWithMotion(AppState state, {required bool reduceMotion}) {
  return withAppProviders(
    state,
    Builder(
      builder: (context) => MediaQuery(
        data: MediaQuery.of(context).copyWith(disableAnimations: reduceMotion),
        child: const MainShell(),
      ),
    ),
  );
}

void main() {
  testWidgets('bottom navigation switches all five destinations', (tester) async {
    final state = await shellState();
    await tester.pumpWidget(withAppProviders(state, const MainShell()));
    await tester.pumpAndSettle();

    expect(find.text('Plan your journey'), findsOneWidget);
    await tester.tap(find.text('Explore'));
    await tester.pumpAndSettle();
    expect(find.text('Explore Maharashtra'), findsOneWidget);

    await tester.tap(find.text('Tickets'));
    await tester.pumpAndSettle();
    expect(find.text('Upcoming'), findsOneWidget);
    expect(find.text('Past'), findsOneWidget);

    await tester.tap(find.text('Alerts'));
    await tester.pumpAndSettle();
    expect(find.textContaining('unread'), findsOneWidget);

    await tester.tap(find.text('Profile'));
    await tester.pumpAndSettle();
    expect(find.text('Guest traveller'), findsOneWidget);
  });

  for (final reduceMotion in [false, true]) {
    testWidgets(
        'a tap shows the new destination on the next frame (reduced motion: $reduceMotion)',
        (tester) async {
      final state = await shellState();
      await tester.pumpWidget(shellWithMotion(state, reduceMotion: reduceMotion));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Explore'));
      await tester.pump();
      expect(find.text('Explore Maharashtra'), findsOneWidget);
    });
  }

  testWidgets('tapping the current destination again changes nothing and sends no request', (tester) async {
    final log = <http.Request>[];
    final state = await shellState(log: log);
    await tester.pumpWidget(withAppProviders(state, const MainShell()));
    await tester.pumpAndSettle();

    final before = log.length;
    await tester.tap(find.text('Home'));
    await tester.pumpAndSettle();
    expect(log.length, before);
    expect(find.text('Plan your journey'), findsOneWidget);
  });

  testWidgets('revisiting a loaded tab keeps its state and does not reload its data', (tester) async {
    final log = <http.Request>[];
    final state = await shellState(log: log);
    await tester.pumpWidget(withAppProviders(state, const MainShell()));
    await tester.pumpAndSettle();

    final before = log.length;
    expect(before, greaterThan(0), reason: 'Home and Explore load their backend data at startup');

    await tester.tap(find.text('Explore'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Home'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Explore'));
    await tester.pumpAndSettle();

    expect(log.length, before);
    expect(find.text('Explore Maharashtra'), findsOneWidget);
  });
}
