import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_motion.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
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
  StopSummary? _origin;
  StopSummary? _destination;
  final _originCtrl = TextEditingController();
  final _destCtrl = TextEditingController();
  bool _searching = false;
  List<StopSummary> _suggested = const [];
  bool _suggestedLoading = true;

  @override
  void initState() {
    super.initState();
    _loadSuggested();
  }

  Future<void> _loadSuggested() async {
    try {
      final stops = await context.read<ApiRepository>().listStops(limit: 6);
      if (!mounted) return;
      setState(() {
        _suggested = stops.where((s) => s.hasName).toList();
        _suggestedLoading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _suggested = const [];
        _suggestedLoading = false;
      });
    }
  }

  @override
  void dispose() { _originCtrl.dispose(); _destCtrl.dispose(); super.dispose(); }

  Future<void> _pickOrigin() async {
    final picked = await Navigator.of(context).push<StopSummary>(
      MaterialPageRoute(builder: (_) => LocationPickerScreen(title: 'Select origin', initialQuery: _originCtrl.text)),
    );
    if (!mounted || picked == null) return;
    setState(() {
      _origin = picked;
      _originCtrl.text = picked.displayName;
    });
  }

  Future<void> _pickDestination() async {
    final picked = await Navigator.of(context).push<StopSummary>(
      MaterialPageRoute(builder: (_) => LocationPickerScreen(title: 'Select destination', initialQuery: _destCtrl.text)),
    );
    if (!mounted || picked == null) return;
    setState(() {
      _destination = picked;
      _destCtrl.text = picked.displayName;
    });
  }

  void _swap() {
    setState(() {
      final o = _origin; _origin = _destination; _destination = o;
      final ot = _originCtrl.text; _originCtrl.text = _destCtrl.text; _destCtrl.text = ot;
    });
  }

  Future<void> _search() async {
    final from = _originCtrl.text.trim();
    final to = _destCtrl.text.trim();
    if (from.isEmpty || to.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Select both origin and destination.')));
      return;
    }
    if (from.toLowerCase() == to.toLowerCase()) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Origin and destination must be different.')));
      return;
    }
    setState(() => _searching = true);
    await context.read<AppState>().addRecentSearch(from, to);
    if (!mounted) return;
    setState(() => _searching = false);
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => JourneyResultsScreen(from: from, to: to)));
  }

  void _applyRecent(String entry) {
    final parts = entry.split(' → ');
    if (parts.length == 2) setState(() { _origin = null; _destination = null; _originCtrl.text = parts[0]; _destCtrl.text = parts[1]; });
  }

  void _applySuggested(StopSummary stop) {
    setState(() {
      _destination = stop;
      _destCtrl.text = stop.displayName;
    });
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final scheme = Theme.of(context).colorScheme;
    final greeting = state.signedIn && (state.profile.name.trim().isNotEmpty)
        ? 'Namaste, ${state.profile.name.split(' ').first}!'
        : 'Namaste, traveller!';

    return ListView(
      padding: const EdgeInsets.fromLTRB(AppSpacing.page, AppSpacing.sm, AppSpacing.page, AppSpacing.xxl),
      children: [
        Reveal(duration: AppMotion.medium, child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(greeting, style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 2),
          Text('Where do you want to go today?', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant)),
        ])),
        const SizedBox(height: AppSpacing.lg),
        Reveal(duration: AppMotion.medium, child: Card(child: Padding(padding: const EdgeInsets.all(AppSpacing.page), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [Icon(Icons.route_rounded, color: scheme.primary), const SizedBox(width: AppSpacing.xs), Text('Plan your journey', style: Theme.of(context).textTheme.titleMedium)]),
          const SizedBox(height: AppSpacing.md),
          _LocationField(controller: _originCtrl, label: 'From', hint: 'Origin stop', icon: Icons.trip_origin, iconColor: scheme.secondary, onTap: _pickOrigin),
          Padding(padding: const EdgeInsets.only(left: 6), child: Row(children: [Container(width: 2, height: 20, color: scheme.outline.withOpacity(0.5)), const SizedBox(width: AppSpacing.md), IconButton.filledTonal(onPressed: _swap, tooltip: 'Swap origin and destination', icon: const Icon(Icons.swap_vert_rounded)), const SizedBox(width: AppSpacing.xs), Text('Swap', style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant))])),
          _LocationField(controller: _destCtrl, label: 'To', hint: 'Destination stop', icon: Icons.location_on_rounded, iconColor: scheme.error, onTap: _pickDestination),
          const SizedBox(height: AppSpacing.md),
          SizedBox(width: double.infinity, child: FilledButton.icon(onPressed: _searching ? null : _search, icon: _searching ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.search_rounded), label: Text(_searching ? 'Searching…' : 'Search journeys'))),
          const SizedBox(height: AppSpacing.xs),
          Text('Search uses backend route/stop data. No schedules/fares/live availability are fabricated.', style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant, fontSize: 11)),
        ])))),
        const SizedBox(height: AppSpacing.lg),
        SectionHeader(title: 'Recent searches', action: state.recentSearches.isEmpty ? null : 'Clear', onAction: () => context.read<AppState>().clearRecentSearches()),
        const SizedBox(height: AppSpacing.xs),
        if (state.recentSearches.isEmpty)
          Card(child: Padding(padding: const EdgeInsets.all(AppSpacing.page), child: Row(children: [Icon(Icons.history, color: scheme.outline), const SizedBox(width: AppSpacing.sm), Expanded(child: Text('Your recent journey searches will appear here.', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant)))])))
        else
          Wrap(spacing: AppSpacing.xs, runSpacing: AppSpacing.xs, children: [for (final entry in state.recentSearches) ActionChip(avatar: const Icon(Icons.history, size: 16), label: Text(entry), onPressed: () => _applyRecent(entry))]),
        const SizedBox(height: AppSpacing.lg),
        const SectionHeader(title: 'Quick actions'),
        const SizedBox(height: AppSpacing.sm),
        GridView.count(crossAxisCount: 4, shrinkWrap: true, physics: const NeverScrollableScrollPhysics(), mainAxisSpacing: AppSpacing.sm, crossAxisSpacing: AppSpacing.sm, childAspectRatio: 0.82, children: [
          _QuickAction(icon: Icons.alt_route_rounded, label: 'Routes', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RoutesScreen()))),
          _QuickAction(icon: Icons.location_on_outlined, label: 'Stops', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const StopsScreen()))),
          _QuickAction(icon: Icons.confirmation_number_outlined, label: 'Tickets', onTap: () => widget.onNavigateTab(2)),
          _QuickAction(icon: Icons.my_location_outlined, label: 'Live track', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LiveTrackingScreen()))),
        ]),
        const SizedBox(height: AppSpacing.lg),
        const SectionHeader(title: 'Suggested destinations'),
        const SizedBox(height: AppSpacing.sm),
        if (_suggestedLoading)
          const Padding(padding: EdgeInsets.all(AppSpacing.sm), child: Center(child: CircularProgressIndicator()))
        else if (_suggested.isEmpty)
          Text('Destinations appear here when the backend returns stops.', style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant))
        else
          Wrap(spacing: AppSpacing.xs, runSpacing: AppSpacing.xs, children: [for (final stop in _suggested) ActionChip(avatar: const Icon(Icons.place_outlined, size: 16), label: Text(stop.displayName), onPressed: () => _applySuggested(stop))]),
        const SizedBox(height: AppSpacing.lg),
        Card(child: ListTile(leading: Icon(Icons.help_outline, color: scheme.primary), title: const Text('Need help?'), subtitle: const Text('FAQ and support (prototype)'), trailing: const Icon(Icons.chevron_right), onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const HelpScreen())))),
      ],
    );
  }
}

class _LocationField extends StatelessWidget {
  const _LocationField({required this.controller, required this.label, required this.hint, required this.icon, required this.iconColor, required this.onTap});
  final TextEditingController controller; final String label; final String hint; final IconData icon; final Color iconColor; final VoidCallback onTap;
  @override
  Widget build(BuildContext context) {
    return TextField(controller: controller, readOnly: true, onTap: onTap, decoration: InputDecoration(labelText: label, hintText: hint, prefixIcon: Icon(icon, color: iconColor), suffixIcon: const Icon(Icons.search)));
  }
}

class _QuickAction extends StatelessWidget {
  const _QuickAction({required this.icon, required this.label, required this.onTap});
  final IconData icon; final String label; final VoidCallback onTap;
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return InkWell(borderRadius: BorderRadius.circular(AppRadii.md), onTap: onTap, child: Ink(decoration: BoxDecoration(color: scheme.surface, borderRadius: BorderRadius.circular(AppRadii.md), border: Border.all(color: scheme.outlineVariant)), child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [Icon(icon, color: scheme.primary), const SizedBox(height: 8), Text(label, style: Theme.of(context).textTheme.labelMedium, textAlign: TextAlign.center)])));
  }
}
