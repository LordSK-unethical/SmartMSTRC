import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../routes/routes_screen.dart';
import '../routes/route_detail_screen.dart';
import '../stops/stops_screen.dart';
import '../stops/stop_detail_screen.dart';
import '../tracking/live_tracking_screen.dart';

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
        _ActionTile(icon: Icons.alt_route_rounded, title: 'Search routes', subtitle: 'Browse backend routes by place or name', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RoutesScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.location_on_outlined, title: 'Find bus stops', subtitle: 'Search backend stops and see details', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const StopsScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.near_me_outlined, title: 'Nearby stops', subtitle: 'Location-based view (location not available)', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const _NearbyStopsScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.map_outlined, title: 'Districts & depots', subtitle: 'Browse districts from the backend', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const _DistrictsScreen()))),
        const SizedBox(height: AppSpacing.sm),
        _ActionTile(icon: Icons.radar_outlined, title: 'Live tracking', subtitle: 'Vehicle tracking (not connected)', onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LiveTrackingScreen()))),
        const SizedBox(height: AppSpacing.lg),
        const SectionHeader(title: 'Routes from the backend'),
        const SizedBox(height: AppSpacing.sm),
        const _PopularRoutes(),
        const SizedBox(height: AppSpacing.md),
        const SectionHeader(title: 'Stops from the backend'),
        const SizedBox(height: AppSpacing.sm),
        const _BrowseStops(),
      ],
    );
  }
}

class _PopularRoutes extends StatefulWidget {
  const _PopularRoutes();

  @override
  State<_PopularRoutes> createState() => _PopularRoutesState();
}

class _PopularRoutesState extends State<_PopularRoutes> {
  late final Future<List<RouteSummary>> _future = context.read<ApiRepository>().listRoutes(limit: 4);

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return FutureBuilder<List<RouteSummary>>(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState != ConnectionState.done) {
          return const Padding(padding: EdgeInsets.all(AppSpacing.md), child: Center(child: CircularProgressIndicator()));
        }
        if (snap.hasError) {
          final error = snap.error;
          final message = error is ApiException ? error.userMessage : 'Could not load routes.';
          return Card(child: ListTile(leading: Icon(Icons.cloud_off_outlined, color: scheme.outline), title: const Text('Routes unavailable'), subtitle: Text(message)));
        }
        final routes = snap.data ?? const <RouteSummary>[];
        if (routes.isEmpty) {
          return const Card(child: Padding(padding: EdgeInsets.all(AppSpacing.md), child: Text('No routes returned by the backend.')));
        }
        return Column(children: [
          for (var i = 0; i < routes.length; i++)
            StaggeredReveal(
              index: i,
              child: Card(
                margin: const EdgeInsets.only(bottom: AppSpacing.xs),
                child: ListTile(
                  leading: Icon(Icons.directions_bus_outlined, color: scheme.primary),
                  title: Text(routes[i].title),
                  subtitle: Text([
                    if (routes[i].routeDistanceKm != null) '${routes[i].routeDistanceKm!.toStringAsFixed(0)} km',
                    if (routes[i].stopCount != null) '${routes[i].stopCount} stops',
                    if (routes[i].routeType != null) routes[i].routeType!,
                  ].join(' • ').ifEmpty('Details not recorded')),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => RouteDetailScreen(routeId: routes[i].routeId, initial: routes[i]))),
                ),
              ),
            ),
        ]);
      },
    );
  }
}

class _BrowseStops extends StatefulWidget {
  const _BrowseStops();

  @override
  State<_BrowseStops> createState() => _BrowseStopsState();
}

class _BrowseStopsState extends State<_BrowseStops> {
  late final Future<List<StopSummary>> _future = context.read<ApiRepository>().listStops(limit: 6);

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<List<StopSummary>>(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState != ConnectionState.done) {
          return const Padding(padding: EdgeInsets.all(AppSpacing.md), child: Center(child: CircularProgressIndicator()));
        }
        if (snap.hasError) {
          final error = snap.error;
          return Text(error is ApiException ? error.userMessage : 'Could not load stops.');
        }
        final stops = (snap.data ?? const <StopSummary>[]).where((s) => s.hasName).toList();
        if (stops.isEmpty) return const Text('No stops returned by the backend.');
        return Wrap(
          spacing: AppSpacing.xs,
          runSpacing: AppSpacing.xs,
          children: [
            for (final s in stops)
              ActionChip(
                avatar: const Icon(Icons.place_outlined, size: 16),
                label: Text(s.displayName),
                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: s.stopId, stopName: s.displayName))),
              ),
          ],
        );
      },
    );
  }
}

class _ActionTile extends StatelessWidget {
  const _ActionTile({required this.icon, required this.title, required this.subtitle, required this.onTap});

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Card(
      child: ListTile(
        leading: Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(color: scheme.primary.withOpacity(0.08), borderRadius: BorderRadius.circular(12)),
          child: Icon(icon, color: scheme.primary),
        ),
        title: Text(title),
        subtitle: Text(subtitle),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }
}

class _NearbyStopsScreen extends StatefulWidget {
  const _NearbyStopsScreen();

  @override
  State<_NearbyStopsScreen> createState() => _NearbyStopsScreenState();
}

class _NearbyStopsScreenState extends State<_NearbyStopsScreen> {
  late final Future<List<StopSummary>> _future = context.read<ApiRepository>().listStops(limit: 10);

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Nearby stops')),
      body: AppPage(
        child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
          const StatusBanner(
            message: 'Device location is not used in this build, so distance is not shown. The list below is backend stops in the order the backend returns them.',
            icon: Icons.near_me_outlined,
          ),
          const SizedBox(height: AppSpacing.md),
          Card(
            child: Container(
              height: 180,
              decoration: BoxDecoration(color: scheme.surfaceContainerHighest, borderRadius: BorderRadius.circular(AppRadii.card)),
              child: Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.map_outlined, size: 48, color: scheme.outline), const SizedBox(height: 8), Text('Map preview (not connected)', style: TextStyle(color: scheme.onSurfaceVariant))])),
            ),
          ),
          const SizedBox(height: AppSpacing.md),
          Text('Backend stops', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: AppSpacing.sm),
          FutureBuilder<List<StopSummary>>(
            future: _future,
            builder: (context, snap) {
              if (snap.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
              if (snap.hasError) {
                final error = snap.error;
                return Text(error is ApiException ? error.userMessage : 'Could not load stops.');
              }
              final stops = (snap.data ?? const <StopSummary>[]).where((s) => s.hasName).toList();
              if (stops.isEmpty) return const Text('No stops returned by the backend.');
              return Column(children: [
                for (final s in stops)
                  Card(
                    margin: const EdgeInsets.only(bottom: AppSpacing.xs),
                    child: ListTile(
                      leading: Icon(Icons.place_outlined, color: scheme.primary),
                      title: Text(s.displayName),
                      subtitle: Text(s.district ?? 'District not recorded'),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: s.stopId, stopName: s.displayName))),
                    ),
                  ),
              ]);
            },
          ),
        ]),
      ),
    );
  }
}

class _DistrictsScreen extends StatefulWidget {
  const _DistrictsScreen();

  @override
  State<_DistrictsScreen> createState() => _DistrictsScreenState();
}

class _DistrictsScreenState extends State<_DistrictsScreen> {
  late final Future<List<DistrictSummary>> _future = context.read<ApiRepository>().listDistricts(limit: 50);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Districts & depots')),
      body: AppPage(
        child: FutureBuilder<List<DistrictSummary>>(
          future: _future,
          builder: (context, snap) {
            if (snap.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
            if (snap.hasError) {
              final error = snap.error;
              return Center(child: Padding(padding: const EdgeInsets.all(AppSpacing.xl), child: Text(error is ApiException ? error.userMessage : 'Could not load districts.', textAlign: TextAlign.center)));
            }
            final districts = snap.data ?? const <DistrictSummary>[];
            if (districts.isEmpty) return const Center(child: Text('No districts returned by the backend.'));
            return ListView(
              padding: const EdgeInsets.all(AppSpacing.page),
              children: [
                const StatusBanner(message: 'Districts from the backend. Counts are as recorded; missing counts show as not recorded.', icon: Icons.info_outline),
                const SizedBox(height: AppSpacing.md),
                for (final d in districts)
                  Card(
                    margin: const EdgeInsets.only(bottom: AppSpacing.xs),
                    child: ListTile(
                      leading: const Icon(Icons.map_outlined),
                      title: Text(d.districtName),
                      subtitle: Text([
                        if (d.division != null) 'Division: ${d.division}',
                        if (d.stopCount != null) '${d.stopCount} stops',
                        if (d.depotCount != null) '${d.depotCount} depots',
                        if (d.routesTraversingCount != null) '${d.routesTraversingCount} routes',
                      ].join(' • ').ifEmpty('Counts not recorded')),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => _DistrictRoutesScreen(district: d))),
                    ),
                  ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _DistrictRoutesScreen extends StatefulWidget {
  const _DistrictRoutesScreen({required this.district});

  final DistrictSummary district;

  @override
  State<_DistrictRoutesScreen> createState() => _DistrictRoutesScreenState();
}

class _DistrictRoutesScreenState extends State<_DistrictRoutesScreen> {
  late final Future<List<RouteSummary>> _future =
      context.read<ApiRepository>().listDistrictRoutes(widget.district.districtId);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.district.districtName)),
      body: AppPage(
        child: FutureBuilder<List<RouteSummary>>(
          future: _future,
          builder: (context, snap) {
            if (snap.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
            if (snap.hasError) {
              final error = snap.error;
              return Center(child: Padding(padding: const EdgeInsets.all(AppSpacing.xl), child: Text(error is ApiException ? error.userMessage : 'Could not load routes.', textAlign: TextAlign.center)));
            }
            final routes = snap.data ?? const <RouteSummary>[];
            if (routes.isEmpty) return const Center(child: Padding(padding: EdgeInsets.all(AppSpacing.xl), child: Text('No routes recorded for this district.')));
            return ListView.separated(
              padding: const EdgeInsets.all(AppSpacing.page),
              itemCount: routes.length,
              separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.sm),
              itemBuilder: (context, i) {
                final r = routes[i];
                return Card(
                  child: ListTile(
                    leading: Icon(Icons.directions_bus_outlined, color: Theme.of(context).colorScheme.primary),
                    title: Text(r.title),
                    subtitle: Text('${r.origin} → ${r.destination}'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => RouteDetailScreen(routeId: r.routeId, initial: r))),
                  ),
                );
              },
            );
          },
        ),
      ),
    );
  }
}

extension on String {
  String ifEmpty(String fallback) => trim().isEmpty ? fallback : this;
}
