import 'package:flutter/material.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/data/demo_data.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../../core/design_system/app_motion.dart';
import '../routes/routes_screen.dart';
import '../stops/stops_screen.dart';
import '../tracking/live_tracking_screen.dart';
import '../routes/route_detail_screen.dart';
import '../stops/stop_detail_screen.dart';

class ExploreScreen extends StatelessWidget {
  const ExploreScreen({super.key, required this.onNavigateTab});
  final void Function(int index) onNavigateTab;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return ListView(
      padding: const EdgeInsets.all(AppSpacing.page),
      children: [
        Text('Explore Maharashtra', style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: 4),
        Text('Find routes, stops, and destinations.', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant)),
        const SizedBox(height: AppSpacing.lg),
        _ActionTile(icon: Icons.alt_route_rounded, title: 'Search routes', subtitle: 'Browse sample route records by place or name', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RoutesScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.location_on_outlined, title: 'Find bus stops', subtitle: 'Search stops and see details (demo)', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const StopsScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.near_me_outlined, title: 'Nearby stops', subtitle: 'Location-based view (unavailable in prototype)', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const _NearbyStopsScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.map_outlined, title: 'Districts & depots', subtitle: 'Browse by district (sample directory)', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const _DistrictsScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.radar_outlined, title: 'Live tracking', subtitle: 'Vehicle tracking (not connected)', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LiveTrackingScreen()))),
        const SizedBox(height: AppSpacing.lg),
        const SectionHeader(title: 'Popular routes'),
        const SizedBox(height: AppSpacing.sm),
        ...DemoData.routes.take(4).toList().asMap().entries.map((e) => StaggeredReveal(
              index: e.key,
              child: Card(
                margin: const EdgeInsets.only(bottom: AppSpacing.xs),
                child: ListTile(
                  leading: Icon(Icons.directions_bus_outlined, color: scheme.primary),
                  title: Text(e.value.name),
                  subtitle: Text('${e.value.distanceKm?.toStringAsFixed(0) ?? '-'} km • ${e.value.stops.length} stops • sample'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => RouteDetailScreen(routeId: e.value.id))),
                ),
              ),
            )),
        const SizedBox(height: AppSpacing.md),
        const SectionHeader(title: 'Browse stops'),
        const SizedBox(height: AppSpacing.sm),
        Wrap(
          spacing: AppSpacing.xs, runSpacing: AppSpacing.xs,
          children: [
            for (final s in DemoData.stops.take(6))
              ActionChip(
                avatar: const Icon(Icons.place_outlined, size: 16),
                label: Text(s.name),
                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: s.id, stopName: s.name))),
              ),
          ],
        ),
      ],
    );
  }
}

class _ActionTile extends StatelessWidget {
  const _ActionTile({required this.icon, required this.title, required this.subtitle, required this.onTap});
  final IconData icon; final String title; final String subtitle; final VoidCallback onTap;
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Card(child: ListTile(
      leading: Container(width: 44, height: 44, decoration: BoxDecoration(color: scheme.primary.withOpacity(0.08), borderRadius: BorderRadius.circular(12)), child: Icon(icon, color: scheme.primary)),
      title: Text(title), subtitle: Text(subtitle), trailing: const Icon(Icons.chevron_right), onTap: onTap,
    ));
  }
}

class _NearbyStopsScreen extends StatelessWidget {
  const _NearbyStopsScreen();
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Nearby stops')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        const StatusBanner(message: 'Live device location is not used in this prototype. The list below shows sample stops with demo distance labels.', icon: Icons.near_me_outlined),
        const SizedBox(height: AppSpacing.md),
        Card(child: Container(
          height: 180,
          decoration: BoxDecoration(color: scheme.surfaceContainerHighest, borderRadius: BorderRadius.circular(AppRadii.card)),
          child: Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.map_outlined, size: 48, color: scheme.outline), const SizedBox(height: 8), Text('Map preview (not connected)', style: TextStyle(color: scheme.onSurfaceVariant))])),
        )),
        const SizedBox(height: AppSpacing.md),
        Text('Sample nearby stops', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: AppSpacing.sm),
        for (final entry in [
          (DemoData.stops[0], '0.8 km (demo)'),
          (DemoData.stops[1], '150 km (demo)'),
          (DemoData.stops[5], '112 km (demo)'),
        ])
          Card(margin: const EdgeInsets.only(bottom: AppSpacing.xs), child: ListTile(
            leading: Icon(Icons.place_outlined, color: scheme.primary),
            title: Text(entry.$1.name),
            subtitle: Text('${entry.$1.district ?? 'Maharashtra'} • ${entry.$2}'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: entry.$1.id, stopName: entry.$1.name))),
          )),
        const SizedBox(height: AppSpacing.sm),
        OutlinedButton.icon(onPressed: () { ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Location permission is not requested in this prototype.'))); }, icon: const Icon(Icons.my_location), label: const Text('Use my location (unavailable)')),
      ])),
    );
  }
}

class _DistrictsScreen extends StatelessWidget {
  const _DistrictsScreen();
  @override
  Widget build(BuildContext context) {
    final districts = <String, List<String>>{};
    for (final s in DemoData.stops) {
      final d = s.district ?? 'Other';
      districts.putIfAbsent(d, () => []).add(s.name);
    }
    final keys = districts.keys.toList()..sort();
    return Scaffold(
      appBar: AppBar(title: const Text('Districts & depots')),
      body: AppPage(child: ListView(
        padding: const EdgeInsets.all(AppSpacing.page),
        children: [
          const StatusBanner(message: 'Sample directory built from local demo stops. Not a complete official depot list.', icon: Icons.info_outline),
          const SizedBox(height: AppSpacing.md),
          for (final d in keys)
            Card(margin: const EdgeInsets.only(bottom: AppSpacing.xs), child: ExpansionTile(
              leading: const Icon(Icons.map_outlined),
              title: Text(d),
              subtitle: Text('${districts[d]!.length} stop(s) (sample)'),
              children: [
                for (final name in districts[d]!)
                  ListTile(title: Text(name), leading: const SizedBox(width: 24), onTap: () {
                    final stop = DemoData.stops.where((s) => s.name == name).firstOrNull;
                    Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: stop?.id, stopName: name)));
                  }),
              ],
            )),
        ],
      )),
    );
  }
}
