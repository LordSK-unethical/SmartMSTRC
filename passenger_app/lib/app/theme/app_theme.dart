import 'package:flutter/material.dart';
import '../../core/design_system/app_tokens.dart';

/// Monochrome Material 3 design system (AMOLED dark / pure white light).
class AppTheme {
  AppTheme._();

  static ThemeData get light => _build(Brightness.light);
  static ThemeData get dark => _build(Brightness.dark);

  static ThemeData _build(Brightness brightness) {
    final isDark = brightness == Brightness.dark;
    final scheme = ColorScheme(
      brightness: brightness,
      primary: isDark ? AppColors.primaryDark : AppColors.primary,
      onPrimary: isDark ? Colors.black : Colors.white,
      secondary: isDark ? AppColors.secondaryDark : AppColors.secondary,
      onSecondary: isDark ? Colors.black : Colors.white,
      tertiary: isDark ? AppColors.textSecondaryDark : AppColors.textSecondary,
      onTertiary: isDark ? Colors.black : Colors.white,
      error: isDark ? AppColors.errorDark : AppColors.error,
      onError: Colors.white,
      surface: isDark ? AppColors.surfaceDark : AppColors.surface,
      onSurface: isDark ? AppColors.textPrimaryDark : AppColors.textPrimary,
      onSurfaceVariant:
          isDark ? AppColors.textSecondaryDark : AppColors.textSecondary,
      outline: isDark ? AppColors.borderDark : AppColors.border,
      outlineVariant:
          isDark ? AppColors.borderSubtleDark : AppColors.borderSubtle,
      shadow: Colors.black,
      scrim: Colors.black,
      inverseSurface: isDark ? AppColors.surface : AppColors.surfaceDark,
      onInverseSurface:
          isDark ? AppColors.textPrimary : AppColors.textPrimaryDark,
      inversePrimary: isDark ? AppColors.primary : AppColors.primaryDark,
      surfaceContainerLowest: isDark ? const Color(0xFF000000) : const Color(0xFFFFFFFF),
      surfaceContainerLow: isDark ? const Color(0xFF0A0A0A) : const Color(0xFFFAFAFA),
      surfaceContainer: isDark ? const Color(0xFF111111) : const Color(0xFFF5F5F5),
      surfaceContainerHigh: isDark ? const Color(0xFF1A1A1A) : const Color(0xFFEEEEEE),
      surfaceContainerHighest: isDark ? const Color(0xFF222222) : const Color(0xFFE8E8E8),
    );

    final base = ThemeData(useMaterial3: true, colorScheme: scheme);
    final textTheme = base.textTheme.copyWith(
      headlineLarge: base.textTheme.headlineLarge?.copyWith(
          fontSize: 34, fontWeight: FontWeight.w700, color: scheme.onSurface, height: 1.15, letterSpacing: -0.5),
      headlineMedium: base.textTheme.headlineMedium?.copyWith(
          fontSize: 30, fontWeight: FontWeight.w700, color: scheme.onSurface, height: 1.2, letterSpacing: -0.3),
      headlineSmall: base.textTheme.headlineSmall?.copyWith(
          fontSize: 24, fontWeight: FontWeight.w700, color: scheme.onSurface, height: 1.25),
      titleLarge: base.textTheme.titleLarge?.copyWith(
          fontSize: 22, fontWeight: FontWeight.w700, color: scheme.onSurface, height: 1.25),
      titleMedium: base.textTheme.titleMedium?.copyWith(
          fontSize: 17, fontWeight: FontWeight.w600, color: scheme.onSurface),
      titleSmall: base.textTheme.titleSmall?.copyWith(
          fontSize: 15, fontWeight: FontWeight.w600, color: scheme.onSurface),
      bodyLarge: base.textTheme.bodyLarge?.copyWith(
          fontSize: 17, color: scheme.onSurface, height: 1.5),
      bodyMedium: base.textTheme.bodyMedium?.copyWith(
          fontSize: 15, color: scheme.onSurface, height: 1.5),
      bodySmall: base.textTheme.bodySmall?.copyWith(
          fontSize: 13, color: scheme.onSurfaceVariant, height: 1.45),
      labelLarge: base.textTheme.labelLarge?.copyWith(
          fontSize: 15, fontWeight: FontWeight.w600),
      labelMedium: base.textTheme.labelMedium?.copyWith(
          fontSize: 13, color: scheme.onSurfaceVariant),
    );

    final borderColor = isDark ? AppColors.borderDark : AppColors.border;
    final radius = BorderRadius.circular(AppRadii.card);

    return base.copyWith(
      textTheme: textTheme,
      scaffoldBackgroundColor:
          isDark ? AppColors.backgroundDark : AppColors.background,
      pageTransitionsTheme: const PageTransitionsTheme(
        builders: {
          TargetPlatform.android: FadeUpwardsPageTransitionsBuilder(),
          TargetPlatform.iOS: CupertinoPageTransitionsBuilder(),
          TargetPlatform.linux: FadeUpwardsPageTransitionsBuilder(),
          TargetPlatform.windows: FadeUpwardsPageTransitionsBuilder(),
          TargetPlatform.macOS: CupertinoPageTransitionsBuilder(),
        },
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: isDark ? AppColors.backgroundDark : AppColors.background,
        foregroundColor: scheme.onSurface,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: textTheme.titleLarge,
        toolbarHeight: 64,
      ),
      cardTheme: CardTheme(
        elevation: 0,
        color: isDark ? AppColors.surfaceDark : AppColors.surface,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: radius,
          side: BorderSide(color: borderColor),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(52, 56),
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.md)),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(52, 56),
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.md)),
          side: BorderSide(color: isDark ? AppColors.borderSubtleDark : const Color(0xFF222222)),
          foregroundColor: scheme.onSurface,
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          minimumSize: const Size(48, 48),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          foregroundColor: scheme.onSurface,
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: isDark ? AppColors.surfaceAltDark : AppColors.surfaceAlt,
        contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 20),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadii.md),
          borderSide: BorderSide(color: borderColor),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadii.md),
          borderSide: BorderSide(color: borderColor),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadii.md),
          borderSide: BorderSide(color: scheme.primary, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadii.md),
          borderSide: BorderSide(color: scheme.error),
        ),
        labelStyle: TextStyle(color: scheme.onSurfaceVariant, fontSize: 15),
        hintStyle: TextStyle(color: isDark ? AppColors.textMutedDark : AppColors.textMuted, fontSize: 15),
        floatingLabelStyle: TextStyle(color: scheme.onSurface, fontWeight: FontWeight.w500),
      ),
      navigationBarTheme: NavigationBarThemeData(
        height: 76,
        elevation: 0,
        backgroundColor: isDark ? AppColors.backgroundDark : AppColors.background,
        surfaceTintColor: Colors.transparent,
        indicatorColor: isDark ? const Color(0xFF1A1A1A) : const Color(0xFFF0F0F0),
        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return IconThemeData(
            color: selected ? scheme.onSurface : scheme.onSurfaceVariant,
            size: 26,
          );
        }),
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            fontSize: 12,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
            color: selected ? scheme.onSurface : scheme.onSurfaceVariant,
          );
        }),
      ),
      chipTheme: base.chipTheme.copyWith(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.pill)),
        side: BorderSide(color: borderColor),
        backgroundColor: isDark ? AppColors.surfaceDark : AppColors.surface,
        selectedColor: isDark ? AppColors.surfaceElevatedDark : AppColors.surfaceElevated,
        labelStyle: TextStyle(color: scheme.onSurface, fontSize: 13, fontWeight: FontWeight.w500),
      ),
      dividerTheme: DividerThemeData(color: borderColor, thickness: 1, space: 1),
      listTileTheme: ListTileThemeData(
        iconColor: scheme.onSurface,
        contentPadding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: 6),
        minVerticalPadding: 14,
        titleTextStyle: textTheme.titleSmall,
        subtitleTextStyle: textTheme.bodySmall,
      ),
      dialogTheme: DialogTheme(
        backgroundColor: isDark ? AppColors.surfaceDark : AppColors.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.lg)),
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: isDark ? AppColors.surfaceDark : AppColors.surface,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: isDark ? AppColors.surfaceElevatedDark : const Color(0xFF222222),
        contentTextStyle: const TextStyle(color: Colors.white, fontSize: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppRadii.sm)),
      ),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? scheme.onPrimary : scheme.onSurfaceVariant),
        trackColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? scheme.primary : scheme.outline),
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(color: scheme.onSurface),
    );
  }

  // Back-compat aliases.
  static const Color accent = AppColors.accent;
  static const Color primary = AppColors.primary;
  static const double space2 = AppSpacing.xs;
  static const double space3 = AppSpacing.sm;
  static const double space4 = AppSpacing.md;
  static const double space6 = AppSpacing.xl;
}
