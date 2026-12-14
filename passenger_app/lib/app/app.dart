import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../features/onboarding/splash_screen.dart';
import 'app_state.dart';
import 'theme/app_theme.dart';

class SmartMsrtcApp extends StatelessWidget {
  const SmartMsrtcApp({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    return MaterialApp(
      title: 'Smart MSRTC',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: state.themeMode,
      locale: state.locale,
      supportedLocales: const [Locale('en'), Locale('mr')],
      home: const SplashScreen(),
    );
  }
}
