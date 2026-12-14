import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';
import '../journeys/journey_results_screen.dart';
import '../journeys/location_picker_screen.dart';
import '../routes/route_detail_screen.dart';

class StopDetailScreen extends StatelessWidget {
  const StopDetailScreen({super.key, this.stopId, this.stopName});
  final String? stopId;
  final String? stopName;

  @override
  Widget build(BuildContext context) {
    final repo = context.read<DemoRepository>();
    final stop = stopId != null ? repo.stopById(stopId!) : (stopName != null ? repo.stopByName(stopName!) : null);
    final scheme = Theme.of(context).colorScheme;
    final name = stop?.name ?? stopName ?? 'Stop';
    final routes = repo.routesServingStop(name);
    return Scaffold(
      appBar: AppBar(title: const Text('Stop details')),
      body: AppPage(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.page),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.page),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [Icon(Icons.location_on, color: scheme.primary), const SizedBox(width: AppSpacing.xs), Expanded(child: Text(name, style: Theme.of(context).textTheme.titleLarge))]),
                  if (stop?.nameMr != null) Padding(padding: const EdgeInsets.only(top: 4), child: Text(stop!.nameMr!, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant))),
                  const SizedBox(height: AppSpacing.sm),
                  Wrap(spacing: 8, runSpacing: 8, children: [
                    if (stop?.type != null) Chip(label: Text(stop!.type!)),
                    if (stop?.district != null) Chip(label: Text(stop!.district!)),
                    Chip(label: Text(stop == null ? 'Sample record' : 'Demo record')),
                  ]),
                ]),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            Card(child: Column(children: [
              _row(context, 'District', stop?.district),
              const Divider(height: 1),
              _row(context, 'Taluka', stop?.taluka),
              const Divider(height: 1),
              _row(context, 'Coordinate status', stop?.coordinateStatus ?? 'Not recorded'),
              const Divider(height: 1),
              _row(context, 'Coordinates', (stop?.latitude != null) ? '${stop!.latitude}, ${stop.longitude} (demo)' : 'Not available'),
            ])),
            const SizedBox(height: AppSpacing.md),
            SectionHeader(title: 'Routes through this stop (${routes.length})'),
            const SizedBox(height: AppSpacing.sm),
            if (routes.isEmpty)
              const Card(child: Padding(padding: EdgeInsets.all(AppSpacing.md), child: Text('No sample routes linked to this stop in the prototype data.')))
            else
              ...routes.map((r) => Card(
                    margin: const EdgeInsets.only(bottom: AppSpacing.xs),
                    child: ListTile(
                      leading: Icon(Icons.alt_route, color: scheme.primary),
                      title: Text(r.name),
                      subtitle: Text('${r.origin} → ${r.destination}'),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => RouteDetailScreen(routeId: r.id))),
                    ),
                  )),
            const SizedBox(height: AppSpacing.md),
            FilledButton.icon(
              icon: const Icon(Icons.directions),
              label: const Text('Plan journey from here'),
              onPressed: () async {
                final dest = await Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => const LocationPickerScreen(title: 'Select destination')),
                );
                if (dest != null && context.mounted) {
                  Navigator.of(context).push(MaterialPageRoute(builder: (_) => JourneyResultsScreen(from: name, to: dest.name)));
                }
              },
            ),
            const SizedBox(height: AppSpacing.sm),
            const StatusBanner(message: 'Stop information shown from local demonstration records. Real-time arrivals are not connected.', icon: Icons.info_outline),
          ],
        ),
      ),
    );
  }

  Widget _row(BuildContext context, String label, String? value) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: 14),
        child: Row(children: [Expanded(child: Text(label)), Text(value ?? 'Not available', style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant))]),
      );
}

