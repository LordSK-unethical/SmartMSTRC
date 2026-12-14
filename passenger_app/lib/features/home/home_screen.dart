import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../prototype/data/demo_data.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../../core/design_system/app_motion.dart';
import '../journeys/location_picker_screen.dart';
import '../journeys/journey_results_screen.dart';
import '../routes/routes_screen.dart';
import '../stops/stops_screen.dart';
import '../tracking/live_tracking_screen.dart';
import '../help/help_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.onNavigateTab});
  final void Function(int index) onNavigateTab;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  DemoStop? _origin;
  DemoStop? _destination;
  final _originCtrl = TextEditingController();
  final _destCtrl = TextEditingController();
  bool _searching = false;

  @override
  void dispose() {
    _originCtrl.dispose();
    _destCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickOrigin() async {
    final picked = await Navigator.of(context).push<DemoStop>(
      MaterialPageRoute(
        builder: (_) => LocationPickerScreen(
          title: 'Select origin',
          initialQuery: _originCtrl.text,
        ),
      ),
    );
    if (picked != null) {
      setState(() {
        _origin = picked;
        _originCtrl.text = picked.name;
      });
    }
  }

  Future<void> _pickDestination() async {
    final picked = await Navigator.of(context).push<DemoStop>(
      MaterialPageRoute(
        builder: (_) => LocationPickerScreen(
          title: 'Select destination',
          initialQuery: _destCtrl.text,
        ),
      ),
    );
    if (picked != null) {
      setState(() {
        _destination = picked;
        _destCtrl.text = picked.name;
      });
    }
  }

  void _swap() {
    setState(() {
      final o = _origin;
      _origin = _destination;
      _destination = o;
      _originCtrl.text = _origin?.name ?? '';
      _destCtrl.text = _destination?.name ?? '';
    });
  }

  Future<void> _search() async {
    final from = _origin?.name ?? _originCtrl.text.trim();
    final to = _destination?.name ?? _destCtrl.text.trim();
    if (from.isEmpty || to.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Select both origin and destination.')),
      );
      return;
    }
    if (from.toLowerCase() == to.toLowerCase()) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Origin and destination must be different.')),
      );
      return;
    }
    setState(() => _searching = true);
    await context.read<AppState>().addRecentSearch(from, to);
    await Future<void>.delayed(const Duration(milliseconds: 450));
    if (!mounted) return;
    setState(() => _searching = false);
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => JourneyResultsScreen(from: from, to: to),
      ),
    );
  }

  void _applyRecent(String entry) {
    final parts = entry.split(' → ');
    if (parts.length == 2) {
      final repo = context.read<DemoRepository>();
      setState(() {
        _origin = repo.stopByName(parts[0]);
        _destination = repo.stopByName(parts[1]);
        _originCtrl.text = parts[0];
        _destCtrl.text = parts[1];
      });
    }
  }

  void _applyPopular(String name) {
    final repo = context.read<DemoRepository>();
    setState(() {
      _destination = repo.stopByName(name);
      _destCtrl.text = name;
    });
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final scheme = Theme.of(context).colorScheme;
    final greeting = state.signedInDemo && state.profile.name.trim().isNotEmpty
        ? 'Namaste, ${state.profile.name.split(' ').first}!'
        : 'Namaste, traveller!';

    return ListView(
      padding: const EdgeInsets.fromLTRB(AppSpacing.page, AppSpacing.sm, AppSpacing.page, AppSpacing.xxl),
      children: [
        // Header
        Reveal(
          duration: AppMotion.medium,
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(greeting, style: Theme.of(context).textTheme.headlineSmall),
                    const SizedBox(height: 2),
                    Text('Where do you want to go today?',
                        style: Theme.of(context)
                            .textTheme
                            .bodyMedium
                            ?.copyWith(color: scheme.onSurfaceVariant)),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: AppSpacing.lg),

        // Journey search card (dominant)
        Reveal(
          duration: AppMotion.medium,
          child: Card(
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.page),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Icon(Icons.route_rounded, color: scheme.primary),
                    const SizedBox(width: AppSpacing.xs),
                    Text('Plan your journey',
                        style: Theme.of(context).textTheme.titleMedium),
                  ],
                ),
                const SizedBox(height: AppSpacing.md),
                _LocationField(
                  controller: _originCtrl,
                  label: 'From',
                  hint: 'Current place / origin stop',
                  icon: Icons.trip_origin,
                  iconColor: scheme.secondary,
                  onTap: _pickOrigin,
                ),
                Padding(
                  padding: const EdgeInsets.only(left: 6),
                  child: Row(
                    children: [
                      Container(width: 2, height: 20, color: scheme.outline.withOpacity( 0.5)),
                      const SizedBox(width: AppSpacing.md),
                      IconButton.filledTonal(
                        onPressed: _swap,
                        tooltip: 'Swap origin and destination',
                        icon: const Icon(Icons.swap_vert_rounded),
                      ),
                      const SizedBox(width: AppSpacing.xs),
                      Text('Swap',
                          style: Theme.of(context)
                              .textTheme
                              .bodySmall
                              ?.copyWith(color: scheme.onSurfaceVariant)),
                    ],
                  ),
                ),
                _LocationField(
                  controller: _destCtrl,
                  label: 'To',
                  hint: 'Destination stop',
                  icon: Icons.location_on_rounded,
                  iconColor: scheme.error,
                  onTap: _pickDestination,
                ),
                const SizedBox(height: AppSpacing.md),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: _searching ? null : _search,
                    icon: _searching
                        ? const SizedBox(
                            width: 18, height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.search_rounded),
                    label: Text(_searching ? 'Searching…' : 'Search journeys'),
                  ),
                ),
                const SizedBox(height: AppSpacing.xs),
                Text(
                  'Demo search over sample route records. No live schedules or fares.',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: scheme.onSurfaceVariant, fontSize: 11),
                ),
              ],
            ),
          ),
        ),
        ),

        const SizedBox(height: AppSpacing.lg),

        // Recent searches
        SectionHeader(
          title: 'Recent searches',
          action: state.recentSearches.isEmpty ? null : 'Clear',
          onAction: () => context.read<AppState>().clearRecentSearches(),
        ),
        const SizedBox(height: AppSpacing.xs),
        if (state.recentSearches.isEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.page),
              child: Row(
                children: [
                  Icon(Icons.history, color: scheme.outline),
                  const SizedBox(width: AppSpacing.sm),
                  Expanded(
                    child: Text('Your recent journey searches will appear here.',
                        style: Theme.of(context)
                            .textTheme
                            .bodyMedium
                            ?.copyWith(color: scheme.onSurfaceVariant)),
                  ),
                ],
              ),
            ),
          )
        else
          Wrap(
            spacing: AppSpacing.xs,
            runSpacing: AppSpacing.xs,
            children: [
              for (final entry in state.recentSearches)
                ActionChip(
                  avatar: const Icon(Icons.history, size: 16),
                  label: Text(entry),
                  onPressed: () => _applyRecent(entry),
                ),
            ],
          ),

        const SizedBox(height: AppSpacing.lg),

        // Quick actions
        const SectionHeader(title: 'Quick actions'),
        const SizedBox(height: AppSpacing.sm),
        GridView.count(
          crossAxisCount: 4,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: AppSpacing.sm,
          crossAxisSpacing: AppSpacing.sm,
          childAspectRatio: 0.82,
          children: [
            _QuickAction(
                icon: Icons.alt_route_rounded,
                label: 'Routes',
                onTap: () => Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const RoutesScreen()))),
            _QuickAction(
                icon: Icons.location_on_outlined,
                label: 'Stops',
                onTap: () => Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const StopsScreen()))),
            _QuickAction(
                icon: Icons.confirmation_number_outlined,
                label: 'Tickets',
                onTap: () => widget.onNavigateTab(2)),
            _QuickAction(
                icon: Icons.my_location_outlined,
                label: 'Live track',
                onTap: () => Navigator.of(context).push(MaterialPageRoute(
                    builder: (_) => const LiveTrackingScreen()))),
            _QuickAction(
                icon: Icons.notifications_outlined,
                label: 'Alerts',
                onTap: () => widget.onNavigateTab(3)),
            _QuickAction(
                icon: Icons.help_outline_rounded,
                label: 'Help',
                onTap: () => Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const HelpScreen()))),
            _QuickAction(
                icon: Icons.map_outlined,
                label: 'Explore',
                onTap: () => widget.onNavigateTab(1)),
            _QuickAction(
                icon: Icons.person_outline,
                label: 'Account',
                onTap: () => widget.onNavigateTab(4)),
          ],
        ),

        const SizedBox(height: AppSpacing.lg),

        // Popular destinations
        const Row(
          children: [
            Expanded(child: SectionHeader(title: 'Popular destinations')),
            DemoBadge(label: 'SAMPLE'),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),
        SizedBox(
          height: 48,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: DemoData.popularDestinations.length,
            separatorBuilder: (_, __) => const SizedBox(width: AppSpacing.xs),
            itemBuilder: (context, i) {
              final name = DemoData.popularDestinations[i];
              return ActionChip(
                avatar: const Icon(Icons.place_outlined, size: 16),
                label: Text(name),
                onPressed: () => _applyPopular(name),
              );
            },
          ),
        ),

        const SizedBox(height: AppSpacing.lg),

        // Announcements (preview)
        Row(
          children: [
            const Expanded(child: SectionHeader(title: 'Announcements')),
            const DemoBadge(label: 'PREVIEW'),
          ],
        ),
        const SizedBox(height: AppSpacing.sm),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.page),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: scheme.primary.withOpacity( 0.10),
                    borderRadius: BorderRadius.circular(AppRadii.md),
                  ),
                  child: Icon(Icons.campaign_outlined, color: scheme.primary),
                ),
                const SizedBox(width: AppSpacing.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Service information preview',
                          style: Theme.of(context).textTheme.titleSmall),
                      const SizedBox(height: 4),
                      Text(
                        'Real MSRTC service announcements are not connected. '
                        'This area will show verified updates when a source is available.',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: scheme.onSurfaceVariant),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _LocationField extends StatelessWidget {
  const _LocationField({
    required this.controller,
    required this.label,
    required this.hint,
    required this.icon,
    required this.iconColor,
    required this.onTap,
  });
  final TextEditingController controller;
  final String label;
  final String hint;
  final IconData icon;
  final Color iconColor;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return TextField(
      controller: controller,
      readOnly: true,
      onTap: onTap,
      decoration: InputDecoration(
        labelText: label,
        hintText: hint,
        prefixIcon: Icon(icon, color: iconColor),
        suffixIcon: const Icon(Icons.arrow_drop_down),
      ),
    );
  }
}

class _QuickAction extends StatelessWidget {
  const _QuickAction({required this.icon, required this.label, required this.onTap});
  final IconData icon;
  final String label;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(AppRadii.md),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: scheme.primary.withOpacity( 0.08),
              borderRadius: BorderRadius.circular(14),
            ),
            child: Icon(icon, color: scheme.primary, size: 24),
          ),
          const SizedBox(height: 6),
          Text(label,
              textAlign: TextAlign.center,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w500)),
        ],
      ),
    );
  }
}
