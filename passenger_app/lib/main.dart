import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'app/app.dart';
import 'core/config/app_config.dart';
import 'core/network/api_client.dart';
import 'core/storage/auth_storage.dart';
import 'features/auth/auth_controller.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final baseUrl = await AppConfig.loadBaseUrl();
  final storage = AuthStorage();
  final api = ApiClient(baseUrl: baseUrl, storage: storage);
  final auth = AuthController(api: api, storage: storage);
  await auth.restore();

  runApp(
    MultiProvider(
      providers: [
        Provider<ApiClient>.value(value: api),
        Provider<AuthStorage>.value(value: storage),
        ChangeNotifierProvider<AuthController>.value(value: auth),
      ],
      child: const SmartMsrtcApp(),
    ),
  );
}
