import 'package:flutter/material.dart';

/// Material 3 design system for Smart MSRTC.
///
/// Palette: deep transit blue primary with a warm amber accent (echoing
/// MSRTC livery) used sparingly for emphasis. All screens consume tokens
/// from here; do not hardcode colors in feature widgets.
class AppTheme {
  static const Color _seed = Color(0xFF0B5FA5);
  static const Color _accent = Color(0xFFE8A020);

  static ThemeData get light => _build(Brightness.light);

  /// Dark counterpart on the same seed palette; the app follows the system
  /// brightness (`ThemeMode.system`) by default.
  static ThemeData get dark => _build(Brightness.dark);

  static ThemeData _build(Brightness brightness) => ThemeData(
        useMaterial3: true,
        colorScheme:
            ColorScheme.fromSeed(seedColor: _seed, brightness: brightness),
        scaffoldBackgroundColor:
            brightness == Brightness.light ? const Color(0xFFF4F7FA) : null,
        appBarTheme: const AppBarTheme(
          backgroundColor: _seed,
          foregroundColor: Colors.white,
          elevation: 0,
        ),
        cardTheme: CardTheme(
          elevation: 0,
          margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
            side: const BorderSide(color: Color(0xFFE1E8F0)),
          ),
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            minimumSize: const Size(48, 52),
            shape:
                RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          ),
        ),
        inputDecorationTheme: InputDecorationTheme(
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
          filled: true,
          fillColor: brightness == Brightness.light ? Colors.white : null,
          contentPadding:
              const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        ),
        navigationBarTheme: const NavigationBarThemeData(
          height: 68,
          labelBehavior: NavigationDestinationLabelBehavior.onlyShowSelected,
        ),
      );

  static const Color accent = _accent;
  static const Color primary = _seed;

  /// Spacing scale (4pt grid).
  static const double space2 = 8;
  static const double space3 = 12;
  static const double space4 = 16;
  static const double space6 = 24;
}
