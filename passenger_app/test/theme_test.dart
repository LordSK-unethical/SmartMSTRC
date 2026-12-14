import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:passenger_app/app/theme/app_theme.dart';
import 'package:passenger_app/core/design_system/app_tokens.dart';

void main() {
  test('light theme is monochrome Material 3', () {
    final theme = AppTheme.light;
    expect(theme.useMaterial3, isTrue);
    expect(theme.brightness, Brightness.light);
    expect(AppTheme.primary, const Color(0xFF111111));
    expect(theme.scaffoldBackgroundColor, const Color(0xFFFFFFFF));
    expect(theme.colorScheme.surface, const Color(0xFFFFFFFF));
    expect(theme.colorScheme.onSurface, const Color(0xFF111111));
  });

  test('dark theme is true AMOLED monochrome', () {
    final theme = AppTheme.dark;
    expect(theme.useMaterial3, isTrue);
    expect(theme.brightness, Brightness.dark);
    expect(theme.scaffoldBackgroundColor, const Color(0xFF000000));
    expect(theme.colorScheme.surface, const Color(0xFF111111));
    expect(theme.colorScheme.primary, const Color(0xFFFFFFFF));
    expect(theme.colorScheme.onPrimary, const Color(0xFF000000));
  });

  test('spacing scale updated for spacious layout', () {
    expect(AppSpacing.page, 24);
    expect(AppSpacing.lg, 24);
    expect(AppSpacing.xl, 32);
    expect(AppTheme.space4, 16);
  });
}
