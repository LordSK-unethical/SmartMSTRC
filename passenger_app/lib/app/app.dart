import 'package:flutter/material.dart';

import '../features/shell/main_shell.dart';
import 'theme/app_theme.dart';

class SmartMsrtcApp extends StatelessWidget {
  const SmartMsrtcApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Smart MSRTC',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: ThemeMode.system,
      home: const MainShell(),
    );
  }
}
