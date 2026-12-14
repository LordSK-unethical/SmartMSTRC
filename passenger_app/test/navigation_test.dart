import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:passenger_app/app/app.dart';
import 'package:passenger_app/core/network/api_client.dart';
import 'package:passenger_app/core/storage/auth_storage.dart';
import 'package:passenger_app/features/auth/auth_controller.dart';
import 'package:provider/provider.dart';

Widget _testApp() {
  final api = ApiClient(
    baseUrl: 'http://test.invalid/api/v1',
    httpClient: MockClient((request) async {
      final path = request.url.path;
      dynamic data = <dynamic>[];
      if (path.endsWith('/health')) {
        data = {
          'status': 'healthy',
          'application': 'Smart MSRTC',
          'environment': 'local'
        };
      }
      return http.Response(
        jsonEncode(
            {'success': true, 'message': 'ok', 'data': data, 'meta': null}),
        200,
        headers: {'content-type': 'application/json'},
      );
    }),
  );
  final storage = AuthStorage();
  final auth = AuthController(api: api, storage: storage);
  return MultiProvider(
    providers: [
      Provider<ApiClient>.value(value: api),
      ChangeNotifierProvider<AuthController>.value(value: auth),
    ],
    child: const SmartMsrtcApp(),
  );
}

void main() {
  testWidgets('shell shows five destinations and switches tabs',
      (tester) async {
    await tester.pumpWidget(_testApp());
    await tester.pumpAndSettle();

    // Home is the landing tab with the journey planner entry point.
    expect(find.text('Smart MSRTC'), findsWidgets);
    expect(find.widgetWithText(NavigationBar, 'Home'), findsOneWidget);
    expect(find.widgetWithText(NavigationBar, 'Explore'), findsOneWidget);
    expect(find.widgetWithText(NavigationBar, 'My Tickets'), findsOneWidget);
    expect(find.widgetWithText(NavigationBar, 'Notifications'), findsOneWidget);
    expect(find.widgetWithText(NavigationBar, 'Profile'), findsOneWidget);

    // Explore tab: route search is present.
    await tester.tap(find.text('Explore'));
    await tester.pumpAndSettle();
    expect(find.text('Search routes (name or place)'), findsOneWidget);

    // My Tickets as guest: honest sign-in prompt, no fake tickets.
    await tester.tap(find.text('My Tickets'));
    await tester.pumpAndSettle();
    expect(find.text('Sign in to view your ticket records.'), findsOneWidget);

    // Notifications: genuine empty state.
    await tester.tap(find.byIcon(Icons.notifications_outlined).first);
    await tester.pumpAndSettle();
    expect(find.text('No notifications'), findsOneWidget);

    // Profile as guest: signed-out state + backend connection controls.
    await tester.tap(find.text('Profile'));
    await tester.pumpAndSettle();
    expect(find.text('You are signed out.'), findsOneWidget);
    expect(find.text('Backend connection'), findsOneWidget);

    // Back to Home restores planner.
    await tester.tap(find.text('Home'));
    await tester.pumpAndSettle();
    expect(find.text('Search journeys'), findsWidgets);
  });
}
