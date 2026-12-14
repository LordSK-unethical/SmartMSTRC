import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'app/app.dart';
import 'app/app_state.dart';
import 'core/storage/preferences_store.dart';
import 'prototype/repositories/demo_repository.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await PreferencesStore.load();
  final appState = AppState(prefs);
  const repo = DemoRepository();

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider<AppState>.value(value: appState),
        Provider<DemoRepository>.value(value: repo),
      ],
      child: const SmartMsrtcApp(),
    ),
  );
}
