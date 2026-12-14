import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:passenger_app/app/app_state.dart';
import 'package:passenger_app/core/storage/preferences_store.dart';
import 'package:passenger_app/features/shell/main_shell.dart';
import 'package:passenger_app/prototype/repositories/demo_repository.dart';

Future<Widget> _shell() async {
  SharedPreferences.setMockInitialValues({'smrt.onboarded': true});
  final prefs = await PreferencesStore.load();
  final state = AppState(prefs);
  return MultiProvider(
    providers: [
      ChangeNotifierProvider<AppState>.value(value: state),
      Provider<DemoRepository>.value(value: const DemoRepository()),
    ],
    child: MaterialApp(theme: ThemeData(useMaterial3: true), home: const MainShell()),
  );
}

void main() {
  testWidgets('Bottom nav switches 5 tabs', (tester) async {
    await tester.pumpWidget(await _shell());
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
}
