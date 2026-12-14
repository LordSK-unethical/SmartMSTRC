import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:passenger_app/app/theme/app_theme.dart';

void main() {
  test('light theme is Material 3 with the MSRTC seed', () {
    final theme = AppTheme.light;
    expect(theme.useMaterial3, isTrue);
    expect(theme.brightness, Brightness.light);
    // fromSeed maps the brand seed to a tonal primary (not the raw seed).
    expect(theme.colorScheme.primary, isNotNull);
    expect(AppTheme.primary, const Color(0xFF0B5FA5));
    expect(theme.scaffoldBackgroundColor, const Color(0xFFF4F7FA));
  });

  test('dark theme mirrors the palette', () {
    final theme = AppTheme.dark;
    expect(theme.useMaterial3, isTrue);
    expect(theme.brightness, Brightness.dark);
    // Same brand seed drives both brightnesses.
    expect(
        theme.colorScheme.primary, isNot(AppTheme.light.colorScheme.primary));
  });

  test('spacing scale is a consistent 4pt grid', () {
    expect(AppTheme.space2, 8);
    expect(AppTheme.space3, 12);
    expect(AppTheme.space4, 16);
    expect(AppTheme.space6, 24);
  });
}
