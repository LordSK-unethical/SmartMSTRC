import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../stops/stop_detail_screen.dart';

class RouteDetailScreen extends StatelessWidget {
  const RouteDetailScreen({super.key, required this.routeId});
  final String routeId;

  @override
  Widget build(BuildContext context) {
    final repo = context.read<DemoRepository>();
    final route = repo.routeById(routeId);
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Route details')),
      body: AppPage(
        child: route == null
            ? const EmptyView(icon: Icons.alt_route, title: 'Route not found', message: 'This demo route record could not be loaded.')
            : ListView(
                padding: const EdgeInsets.all(AppSpacing.page),
                children: [
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(AppSpacing.page),
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Row(children: [Expanded(child: Text(route.name, style: Theme.of(context).textTheme.titleLarge)), const DemoBadge(label: 'SAMPLE')]),
                        const SizedBox(height: AppSpacing.xs),
                        Text('${route.origin} → ${route.destination}', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant)),
                        const SizedBox(height: AppSpacing.sm),
                        Wrap(spacing: 8, runSpacing: 8, children: [
                          _pill(context, Icons.category_outlined, route.type ?? 'Route'),
                          _pill(context, Icons.straighten, '${route.distanceKm?.toStringAsFixed(0) ?? '-'} km'),
                          _pill(context, Icons.schedule, route.estimatedDuration ?? 'Duration N/A'),
                          _pill(context, Icons.signpost_outlined, '${route.stops.length} stops'),
                        ]),
                      ]),
                    ),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  const StatusBanner(message: 'Map preview and live vehicle positions are not available in this prototype. Stop order is sample data.', icon: Icons.map_outlined),
                  const SizedBox(height: AppSpacing.md),
                  Text('Stops (in order)', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: AppSpacing.sm),
                  Card(
                    child: Column(children: [
                      for (var i = 0; i < route.stops.length; i++) ...[
                        StaggeredReveal(
                          index: i,
                          maxItems: 10,
                          child: ListTile(
                            leading: CircleAvatar(
                              radius: 14,
                              backgroundColor: (i == 0 || i == route.stops.length - 1) ? scheme.primary : scheme.surfaceContainerHighest,
                              child: Text('${i + 1}', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: (i == 0 || i == route.stops.length - 1) ? scheme.onPrimary : scheme.onSurfaceVariant)),
                            ),
                            title: Text(route.stops[i]),
                            subtitle: Text(i == 0 ? 'Origin' : i == route.stops.length - 1 ? 'Destination' : 'Intermediate stop'),
                            trailing: const Icon(Icons.chevron_right),
                            onTap: () {
                              final stop = repo.stopByName(route.stops[i]);
                              Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: stop?.id, stopName: route.stops[i])));
                            },
                          ),
                        ),
                        if (i != route.stops.length - 1) const Divider(height: 1, indent: 56),
                      ],
                    ]),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  Text('Service information', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: AppSpacing.sm),
                  Card(child: Column(children: [
                    ListTile(leading: const Icon(Icons.directions_bus_outlined), title: const Text('Service category'), subtitle: Text(route.serviceCategory ?? 'Not available')),
                    const Divider(height: 1),
                    const ListTile(leading: Icon(Icons.payments_outlined), title: Text('Fare'), subtitle: Text('Not available — no fare data fabricated')),
                    const Divider(height: 1),
                    const ListTile(leading: Icon(Icons.schedule), title: Text('Schedule'), subtitle: Text('Not available — no official timings fabricated')),
                  ])),
                ],
              ),
      ),
    );
  }

  Widget _pill(BuildContext context, IconData icon, String label) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(color: scheme.surfaceContainerHigh, borderRadius: BorderRadius.circular(AppRadii.pill)),
      child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(icon, size: 14, color: scheme.onSurfaceVariant), const SizedBox(width: 4), Text(label, style: TextStyle(fontSize: 12, color: scheme.onSurfaceVariant))]),
    );
  }
}
