import 'package:flutter/material.dart';

/// Central monochrome design tokens for Smart MSRTC passenger UI.
/// Pure AMOLED black (dark) + pure white (light). No blue identity.
class AppColors {
  AppColors._();

  // Light
  static const primary = Color(0xFF111111); // primary action = near-black
  static const secondary = Color(0xFF444444);
  static const accent = Color(0xFF111111); // keep monochrome; semantic only elsewhere
  static const background = Color(0xFFFFFFFF);
  static const surface = Color(0xFFFFFFFF);
  static const surfaceAlt = Color(0xFFF5F5F5);
  static const surfaceElevated = Color(0xFFEEEEEE);
  static const textPrimary = Color(0xFF111111);
  static const textSecondary = Color(0xFF777777);
  static const textMuted = Color(0xFF999999);
  static const border = Color(0xFFE5E5E5);
  static const borderSubtle = Color(0xFFDDDDDD);
  static const success = Color(0xFF1E8E5A);
  static const warning = Color(0xFFB26A00);
  static const error = Color(0xFFD92D20);

  // Dark (true AMOLED)
  static const primaryDark = Color(0xFFFFFFFF); // primary action = white
  static const secondaryDark = Color(0xFFD0D0D0);
  static const accentDark = Color(0xFFFFFFFF);
  static const backgroundDark = Color(0xFF000000);
  static const surfaceDark = Color(0xFF111111);
  static const surfaceAltDark = Color(0xFF1A1A1A);
  static const surfaceElevatedDark = Color(0xFF222222);
  static const textPrimaryDark = Color(0xFFFFFFFF);
  static const textSecondaryDark = Color(0xFFA0A0A0);
  static const textMutedDark = Color(0xFF707070);
  static const borderDark = Color(0xFF292929);
  static const borderSubtleDark = Color(0xFF333333);
  static const successDark = Color(0xFF5CCB8A);
  static const warningDark = Color(0xFFF2B45A);
  static const errorDark = Color(0xFFFF6B6B);
}

class AppSpacing {
  AppSpacing._();
  static const double xxs = 4;
  static const double xs = 8;
  static const double sm = 12;
  static const double md = 16;
  static const double lg = 24; // increased
  static const double xl = 32;
  static const double xxl = 40;
  static const double xxxl = 48;
  static const double page = 24; // screen horizontal padding
}

class AppRadii {
  AppRadii._();
  static const double sm = 12;
  static const double md = 16;
  static const double card = 20;
  static const double lg = 24;
  static const double pill = 999;
}

class AppBreakpoints {
  AppBreakpoints._();
  static const double contentMaxWidth = 760;
  static const double wide = 900;
}
