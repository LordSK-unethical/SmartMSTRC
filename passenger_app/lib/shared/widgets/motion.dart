import 'package:flutter/material.dart';

import '../../core/design_system/app_motion.dart';

/// Subtle fade + small slide-up reveal. Respects reduced motion.
/// Kept lightweight: one-shot tween, small offset, no stagger delay loops.
class Reveal extends StatelessWidget {
  const Reveal({
    super.key,
    required this.child,
    this.duration = AppMotion.fast,
    this.offsetY = 8,
  });
  final Widget child;
  final Duration duration;
  final double offsetY;

  @override
  Widget build(BuildContext context) {
    if (AppMotion.reduceMotion(context)) return child;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.0, end: 1.0),
      duration: duration,
      curve: Curves.easeOutCubic,
      child: child,
      builder: (context, t, child) => Opacity(
        opacity: t,
        child: Transform.translate(
          offset: Offset(0, (1 - t) * offsetY),
          child: child,
        ),
      ),
    );
  }
}

/// Lightweight staggered reveal: caps items and disables under reduced motion.
/// Prefer using only for small, first-visible sets.
class StaggeredReveal extends StatelessWidget {
  const StaggeredReveal({
    super.key,
    required this.index,
    required this.child,
    this.maxItems = 6,
  });
  final int index;
  final Widget child;
  final int maxItems;

  @override
  Widget build(BuildContext context) {
    if (index >= maxItems || AppMotion.reduceMotion(context)) return child;
    // Use a short, fixed delay via Interval-like total duration. Kept bounded.
    final ms = 160 + (index * 30);
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.0, end: 1.0),
      duration: Duration(milliseconds: ms),
      curve: Curves.easeOutCubic,
      child: child,
      builder: (context, t, child) => Opacity(
        opacity: t,
        child: Transform.translate(
          offset: Offset(0, (1 - t) * 6),
          child: child,
        ),
      ),
    );
  }
}

/// Animated press feedback (subtle scale). For tappable surfaces.
class PressScale extends StatefulWidget {
  const PressScale({
    super.key,
    required this.child,
    this.onTap,
    this.pressedScale = 0.985,
  });
  final Widget child;
  final VoidCallback? onTap;
  final double pressedScale;

  @override
  State<PressScale> createState() => _PressScaleState();
}

class _PressScaleState extends State<PressScale> {
  bool _pressed = false;
  void _set(bool v) {
    if (_pressed == v) return;
    setState(() => _pressed = v);
  }

  @override
  Widget build(BuildContext context) {
    final reduce = AppMotion.reduceMotion(context);
    final scale = (_pressed && !reduce) ? widget.pressedScale : 1.0;
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTapDown: widget.onTap == null ? null : (_) => _set(true),
      onTapUp: widget.onTap == null ? null : (_) => _set(false),
      onTapCancel: widget.onTap == null ? null : () => _set(false),
      onTap: widget.onTap,
      child: AnimatedScale(
        scale: scale,
        duration: reduce ? Duration.zero : const Duration(milliseconds: 90),
        curve: Curves.easeOut,
        child: widget.child,
      ),
    );
  }
}

/// Consistent page route: subtle fade + small slide. Respects reduced motion.
class AppPageRoute<T> extends PageRouteBuilder<T> {
  AppPageRoute({required Widget page, super.settings})
      : super(
          transitionDuration: const Duration(milliseconds: 220),
          reverseTransitionDuration: const Duration(milliseconds: 200),
          pageBuilder: (context, animation, secondaryAnimation) => page,
          transitionsBuilder: (context, animation, secondaryAnimation, child) {
            final reduce = AppMotion.reduceMotion(context);
            if (reduce) return child;
            final curved = CurvedAnimation(
              parent: animation,
              curve: Curves.easeOutCubic,
              reverseCurve: Curves.easeInCubic,
            );
            return FadeTransition(
              opacity: curved,
              child: SlideTransition(
                position: Tween<Offset>(
                  begin: const Offset(0, 0.02),
                  end: Offset.zero,
                ).animate(curved),
                child: child,
              ),
            );
          },
        );
}

Future<T?> pushAppPage<T>(BuildContext context, Widget page) {
  return Navigator.of(context).push<T>(AppPageRoute<T>(page: page));
}
