import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/design_system/app_motion.dart';
import '../home/home_screen.dart';
import '../explore/explore_screen.dart';
import '../tickets/tickets_screen.dart';
import '../notifications/notifications_screen.dart';
import '../profile/profile_screen.dart';

class MainShell extends StatefulWidget {
  const MainShell({super.key, this.initialIndex = 0});
  final int initialIndex;
  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  late int _index = widget.initialIndex;

  void goToTab(int index) {
    if (index == _index) return;
    setState(() => _index = index);
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final titles = [
      t(state, en: 'Smart MSRTC', mr: 'स्मार्ट MSRTC'),
      t(state, en: 'Explore', mr: 'एक्सप्लोर'),
      t(state, en: 'My Tickets', mr: 'माझी तिकिटे'),
      t(state, en: 'Alerts', mr: 'सूचना'),
      t(state, en: 'Profile', mr: 'प्रोफाइल'),
    ];

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: AppBreakpoints.contentMaxWidth),
            child: Column(
              children: [
                _TopBar(
                  title: titles[_index],
                  onNotifications: () => goToTab(3),
                  onProfile: () => goToTab(4),
                ),
                Expanded(
                  child: IndexedStack(
                    index: _index,
                    children: [
                      HomeScreen(onNavigateTab: goToTab),
                      ExploreScreen(onNavigateTab: goToTab),
                      const TicketsScreen(embedded: true),
                      const NotificationsScreen(embedded: true),
                      ProfileScreen(embedded: true, onNavigateTab: goToTab),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
      bottomNavigationBar: _AnimatedBottomNav(
        selectedIndex: _index,
        onSelected: goToTab,
        items: [
          _NavItem(
            icon: Icons.home_outlined,
            selectedIcon: Icons.home_rounded,
            label: t(state, en: 'Home', mr: 'होम'),
          ),
          _NavItem(
            icon: Icons.explore_outlined,
            selectedIcon: Icons.explore_rounded,
            label: t(state, en: 'Explore', mr: 'एक्सप्लोर'),
          ),
          _NavItem(
            icon: Icons.confirmation_number_outlined,
            selectedIcon: Icons.confirmation_number,
            label: t(state, en: 'Tickets', mr: 'तिकिटे'),
          ),
          _NavItem(
            icon: Icons.notifications_outlined,
            selectedIcon: Icons.notifications_rounded,
            label: t(state, en: 'Alerts', mr: 'सूचना'),
          ),
          _NavItem(
            icon: Icons.person_outline,
            selectedIcon: Icons.person_rounded,
            label: t(state, en: 'Profile', mr: 'प्रोफाइल'),
          ),
        ],
      ),
    );
  }
}

String t(AppState state, {required String en, required String mr}) =>
    state.locale.languageCode == 'mr' ? mr : en;

class _NavItem {
  const _NavItem({required this.icon, required this.selectedIcon, required this.label});
  final IconData icon;
  final IconData selectedIcon;
  final String label;
}

class _AnimatedBottomNav extends StatelessWidget {
  const _AnimatedBottomNav({
    required this.selectedIndex,
    required this.onSelected,
    required this.items,
  });
  final int selectedIndex;
  final ValueChanged<int> onSelected;
  final List<_NavItem> items;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final reduce = AppMotion.reduceMotion(context);
    final duration =
        AppMotion.duration(context, const Duration(milliseconds: 220));
    const curve = Curves.easeOutCubic;

    return SafeArea(
      top: false,
      child: Container(
        decoration: BoxDecoration(
          color: scheme.surface,
          border: Border(top: BorderSide(color: scheme.outlineVariant)),
        ),
        padding: const EdgeInsets.fromLTRB(8, 8, 8, 8),
        child: Row(
          children: [
            for (var i = 0; i < items.length; i++)
              Expanded(
                child: _NavButton(
                  item: items[i],
                  selected: i == selectedIndex,
                  onTap: () => onSelected(i),
                  duration: duration,
                  curve: curve,
                  scheme: scheme,
                  reduce: reduce,
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _NavButton extends StatelessWidget {
  const _NavButton({
    required this.item,
    required this.selected,
    required this.onTap,
    required this.duration,
    required this.curve,
    required this.scheme,
    required this.reduce,
  });
  final _NavItem item;
  final bool selected;
  final VoidCallback onTap;
  final Duration duration;
  final Curve curve;
  final ColorScheme scheme;
  final bool reduce;

  @override
  Widget build(BuildContext context) {
    final fg = selected ? scheme.onSurface : scheme.onSurfaceVariant;
    return Semantics(
      selected: selected,
      button: true,
      label: item.label,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 4),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              AnimatedContainer(
                duration: duration,
                curve: curve,
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                decoration: BoxDecoration(
                  color: selected ? scheme.surfaceContainerHigh : Colors.transparent,
                  borderRadius: BorderRadius.circular(999),
                  border: Border.all(
                    color: selected ? scheme.outline : Colors.transparent,
                    width: 1,
                  ),
                ),
                child: AnimatedScale(
                  scale: selected ? 1.0 : 0.96,
                  duration: duration,
                  curve: curve,
                  child: Icon(
                    selected ? item.selectedIcon : item.icon,
                    size: 24,
                    color: fg,
                  ),
                ),
              ),
              const SizedBox(height: 4),
              AnimatedDefaultTextStyle(
                duration: duration,
                curve: curve,
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
                  color: fg,
                  height: 1.1,
                ),
                child: Text(item.label, maxLines: 1, overflow: TextOverflow.ellipsis),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _TopBar extends StatelessWidget {
  const _TopBar({
    required this.title,
    required this.onNotifications,
    required this.onProfile,
  });
  final String title;
  final VoidCallback onNotifications;
  final VoidCallback onProfile;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.fromLTRB(AppSpacing.page, AppSpacing.sm, AppSpacing.page, AppSpacing.xs),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: scheme.onSurface,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(Icons.directions_bus_rounded, color: scheme.surface, size: 22),
          ),
          const SizedBox(width: AppSpacing.sm),
          Expanded(
            child: AnimatedSwitcher(
              duration: AppMotion.duration(context, const Duration(milliseconds: 180)),
              switchInCurve: AppMotion.enter,
              switchOutCurve: AppMotion.exit,
              child: Align(
                key: ValueKey<String>(title),
                alignment: Alignment.centerLeft,
                child: Text(
                  title,
                  style: Theme.of(context).textTheme.titleLarge,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Alerts',
            onPressed: onNotifications,
            icon: const Icon(Icons.notifications_none_rounded),
          ),
          IconButton(
            tooltip: 'Profile',
            onPressed: onProfile,
            icon: const Icon(Icons.person_outline_rounded),
          ),
        ],
      ),
    );
  }
}
