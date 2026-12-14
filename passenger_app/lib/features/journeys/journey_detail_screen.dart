import 'package:flutter/material.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../routes/route_detail_screen.dart';

class JourneyDetailScreen extends StatelessWidget {
  const JourneyDetailScreen({super.key, required this.from, required this.to, required this.plan});
  final String from;
  final String to;
  final DemoJourneyPlan plan;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Journey details')),
      body: AppPage(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.page),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.page),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(children: [
                      Expanded(child: Text('$from → $to', style: Theme.of(context).textTheme.titleLarge)),
                      const DemoBadge(label: 'SAMPLE'),
                    ]),
                    const SizedBox(height: AppSpacing.xs),
                    Text(
                      plan.isDirect ? 'Direct route (sample)' : '1 transfer (sample) • change at ${plan.transferStop}',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            const StatusBanner(
              message: 'This journey is assembled from local sample route data. Official fares, schedules, and live status are not available.',
              icon: Icons.info_outline,
            ),
            const SizedBox(height: AppSpacing.md),
            for (var i = 0; i < plan.legs.length; i++) ...[
              if (i > 0) ...[
                const SizedBox(height: AppSpacing.sm),
                Reveal(
                  child: Row(children: [
                    const Expanded(child: Divider()),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm),
                      child: Chip(
                        avatar: const Icon(Icons.swap_horiz, size: 16),
                        label: Text('Transfer at ${plan.legs[i].boarding}'),
                      ),
                    ),
                    const Expanded(child: Divider()),
                  ]),
                ),
                const SizedBox(height: AppSpacing.sm),
              ],
              StaggeredReveal(index: i, child: _LegCard(leg: plan.legs[i], index: i + 1)),
            ],
            const SizedBox(height: AppSpacing.md),
            Text('Service information', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            const Card(
              child: Column(
                children: [
                  _InfoRow(label: 'Fare', value: 'Not available'),
                  Divider(height: 1),
                  _InfoRow(label: 'Schedule / departure', value: 'Not available'),
                  Divider(height: 1),
                  _InfoRow(label: 'Seat availability', value: 'Not available'),
                  Divider(height: 1),
                  _InfoRow(label: 'Live status', value: 'Not connected'),
                ],
              ),
            ),
            const SizedBox(height: AppSpacing.xl),
          ],
        ),
      ),
    );
  }
}

class _LegCard extends StatelessWidget {
  const _LegCard({required this.leg, required this.index});
  final DemoJourneyLeg leg;
  final int index;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final stops = [leg.boarding, ...leg.intermediate, leg.alighting];
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.page),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                CircleAvatar(
                  radius: 14,
                  backgroundColor: scheme.primary.withOpacity( 0.12),
                  child: Text('$index', style: TextStyle(color: scheme.primary, fontWeight: FontWeight.w700, fontSize: 12)),
                ),
                const SizedBox(width: AppSpacing.sm),
                Expanded(
                  child: Text(leg.route.name, style: Theme.of(context).textTheme.titleSmall),
                ),
                TextButton(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(
                    builder: (_) => RouteDetailScreen(routeId: leg.route.id),
                  )),
                  child: const Text('Route'),
                ),
              ],
            ),
            const SizedBox(height: AppSpacing.sm),
            for (var i = 0; i < stops.length; i++)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Column(
                      children: [
                        Icon(
                          i == 0
                              ? Icons.trip_origin
                              : (i == stops.length - 1 ? Icons.location_on : Icons.radio_button_unchecked),
                          size: 18,
                          color: i == 0
                              ? scheme.secondary
                              : (i == stops.length - 1 ? scheme.error : scheme.outline),
                        ),
                        if (i != stops.length - 1)
                          Container(width: 2, height: 18, color: scheme.outline.withOpacity( 0.5)),
                      ],
                    ),
                    const SizedBox(width: AppSpacing.sm),
                    Expanded(
                      child: Text(
                        stops[i],
                        style: TextStyle(
                          fontWeight: (i == 0 || i == stops.length - 1) ? FontWeight.w600 : FontWeight.w400,
                          color: (i == 0 || i == stops.length - 1) ? scheme.onSurface : scheme.onSurfaceVariant,
                        ),
                      ),
                    ),
                    if (i == 0)
                      Text('Board', style: TextStyle(fontSize: 11, color: scheme.secondary, fontWeight: FontWeight.w600)),
                    if (i == stops.length - 1)
                      Text('Alight', style: TextStyle(fontSize: 11, color: scheme.error, fontWeight: FontWeight.w600)),
                  ],
                ),
              ),
            const SizedBox(height: AppSpacing.xs),
            Text('Distance/duration: ${leg.route.estimatedDuration ?? "Not available"}',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
          ],
        ),
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.label, required this.value});
  final String label;
  final String value;
  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: 14),
      child: Row(
        children: [
          Expanded(child: Text(label)),
          Text(value, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant)),
        ],
      ),
    );
  }
}
