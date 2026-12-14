import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'app/app.dart';
import 'app/app_state.dart';
import 'app/config_error_app.dart';
import 'core/config/app_config.dart';
import 'core/network/api_client.dart';
import 'core/network/api_repository.dart';
import 'core/storage/auth_storage.dart';
import 'core/storage/preferences_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await PreferencesStore.load();
  final config = AppConfig.current(savedDevelopmentBaseUrl: prefs.apiBaseUrl);
  if (!config.isValid) {
    runApp(ConfigErrorApp(message: config.error!));
    return;
  }

  final storage = AuthStorage();
  final api = ApiClient(baseUrl: config.baseUrl!, storage: storage);
  final repo = ApiRepository(api);
  final appState = AppState(
    prefs,
    api: api,
    repo: repo,
    authStorage: storage,
    config: config,
  );
  unawaited(appState.restoreSession());

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider<AppState>.value(value: appState),
        Provider<ApiRepository>.value(value: repo),
      ],
      child: const SmartMsrtcApp(),
    ),
  );
}
