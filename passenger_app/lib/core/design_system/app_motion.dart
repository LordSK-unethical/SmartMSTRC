import 'package:flutter/widgets.dart';

/// Central motion tokens for Smart MSRTC.
/// Purposeful, restrained, consistent. See docs/app-animation-skill.md.
class AppMotion {
  AppMotion._();

  /// Compile-time kill switch for performance diagnosis:
  /// flutter run --dart-define=SMRTC_ANIMATIONS=false
  static const bool enabled =
      bool.fromEnvironment('SMRTC_ANIMATIONS', defaultValue: true);

  // Durations (starting points; keep responsive)
  static const Duration instant = Duration.zero;
  static const Duration micro = Duration(milliseconds: 120);
  static const Duration fast = Duration(milliseconds: 180);
  static const Duration normal = Duration(milliseconds: 240);
  static const Duration medium = Duration(milliseconds: 300);
  static const Duration slow = Duration(milliseconds: 360);
  static const Duration stagger = Duration(milliseconds: 40);

  // Curves
  static const Curve enter = Curves.easeOutCubic;
  static const Curve exit = Curves.easeInCubic;
  static const Curve standard = Curves.easeInOutCubic;
  static const Curve emphasized = Curves.fastOutSlowIn;

  static bool reduceMotion(BuildContext context) {
    if (!enabled) return true;
    final mq = MediaQuery.maybeOf(context);
    return mq?.disableAnimations ?? false;
  }

  static Duration duration(BuildContext context, Duration normalDuration) {
    return reduceMotion(context) ? Duration.zero : normalDuration;
  }

  /// Caps stagger so lists remain responsive.
  static Duration staggerFor(BuildContext context, int index,
      {int maxItems = 8}) {
    if (reduceMotion(context)) return Duration.zero;
    final i = index.clamp(0, maxItems);
    return stagger * i;
  }
}
