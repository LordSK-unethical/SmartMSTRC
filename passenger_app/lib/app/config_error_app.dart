import 'package:flutter/material.dart';

import '../core/design_system/app_tokens.dart';
import 'theme/app_theme.dart';

/// Shown instead of the app when the build's backend configuration is invalid.
/// The app never guesses a server in that case.
class ConfigErrorApp extends StatelessWidget {
  const ConfigErrorApp({super.key, required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    return MaterialApp(
      title: 'Smart MSRTC',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      home: Scaffold(
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.page),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Backend configuration error', style: textTheme.headlineSmall),
                const SizedBox(height: AppSpacing.sm),
                Text(message, style: textTheme.bodyLarge),
                const SizedBox(height: AppSpacing.lg),
                Text(
                  'Examples:\n'
                  '• flutter run --dart-define=APP_ENV=development\n'
                  '• flutter run --dart-define=APP_ENV=staging '
                  '--dart-define=API_BASE_URL=https://<staging-host>/api/v1',
                  style: textTheme.bodySmall,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
