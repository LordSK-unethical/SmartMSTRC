import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';

/// Journey results backed by GET /journeys (backend-authoritative planning).
class JourneyResultsScreen extends StatefulWidget {
  const JourneyResultsScreen({
    super.key,
    required this.from,
    required this.to,
    this.maxLegs = 2,
  });

  final String from;
  final String to;
  final int maxLegs;

  @override
  State<JourneyResultsScreen> createState() => _JourneyResultsScreenState();
}

class _JourneyResultsScreenState extends State<JourneyResultsScreen> {
  late Future<_Results> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<_Results> _load() async {
    final api = context.read<ApiClient>();
    final data = asMap(await api.get('/journeys', query: {
      'from': widget.from,
      'to': widget.to,
      'legs': '${widget.maxLegs}',
      'limit': '20',
    }));
    return _Results(
      plans: [
        for (final p in asList(data['results'])) JourneyPlan.fromJson(asMap(p))
      ],
      note: data['note'] as String?,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('${widget.from} → ${widget.to}')),
      body: FutureBuilder<_Results>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView(message: 'Finding journeys…');
          }
          if (snapshot.hasError) {
            final error = snapshot.error;
            final message = error is ApiException
                ? error.userMessage
                : 'Could not load journeys. Please try again.';
            return ErrorView(
              message: message,
              onRetry: () => setState(() => _future = _load()),
            );
          }
          final results = snapshot.data!;
          if (results.plans.isEmpty) {
            return EmptyView(
              icon: Icons.route_outlined,
              title: 'No journey found',
              message: results.note ??
                  'No direct or one-transfer journey exists in the available dataset for this pair.',
            );
          }
          return ListView(
            padding: const EdgeInsets.symmetric(vertical: AppTheme.space3),
            children: [
              Padding(
                padding:
                    const EdgeInsets.symmetric(horizontal: AppTheme.space4),
                child: Text(
                  '${results.plans.length} journey option(s) • '
                  '${widget.maxLegs == 2 ? 'direct first, then one-transfer' : 'direct only'}',
                ),
              ),
              const SizedBox(height: AppTheme.space2),
              for (final plan in results.plans) JourneyPlanCard(plan: plan),
            ],
          );
        },
      ),
    );
  }
}

class _Results {
  const _Results({required this.plans, this.note});
  final List<JourneyPlan> plans;
  final String? note;
}

/// Renders one plan (1 or 2 legs). Pure presentation — planning logic stays
/// on the backend.
class JourneyPlanCard extends StatelessWidget {
  const JourneyPlanCard({super.key, required this.plan});

  final JourneyPlan plan;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppTheme.space4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  plan.legCount == 1 ? Icons.directions_bus : Icons.swap_horiz,
                  color: AppTheme.primary,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    plan.legCount == 1 ? 'Direct journey' : 'One transfer',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                if (plan.legCount > 1)
                  Chip(
                    label: Text(
                        'Change at ${plan.legs.first.destinationStop.stopName ?? plan.transferStopId ?? ''}'),
                    visualDensity: VisualDensity.compact,
                  ),
              ],
            ),
            const SizedBox(height: AppTheme.space3),
            for (var i = 0; i < plan.legs.length; i++) ...[
              if (i > 0)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 4),
                  child: Row(
                    children: [
                      Icon(Icons.compare_arrows, size: 18),
                      SizedBox(width: 8),
                      Text('Transfer here'),
                    ],
                  ),
                ),
              _LegView(leg: plan.legs[i]),
            ],
            const SizedBox(height: AppTheme.space2),
            const Text(
              'Route-based suggestion from observed services. Departure times '
              'are not guaranteed — check the service list on the route page.',
              style: TextStyle(fontSize: 12),
            ),
          ],
        ),
      ),
    );
  }
}

class _LegView extends StatelessWidget {
  const _LegView({required this.leg});

  final JourneyLeg leg;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          leg.routeName ?? leg.routeId,
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: 4),
        _StopLine(stop: leg.boardingStop, isBoarding: true),
        if (leg.intermediateStops.isNotEmpty)
          ExpansionTile(
            tilePadding: EdgeInsets.zero,
            title: Text('${leg.intermediateStops.length} intermediate stop(s)'),
            children: [
              for (final stop in leg.intermediateStops)
                ListTile(
                  dense: true,
                  leading: Text('${stop.stopSequence}'),
                  title: Text(stop.stopName ?? stop.stopId),
                  subtitle: stop.district != null ? Text(stop.district!) : null,
                ),
            ],
          ),
        _StopLine(stop: leg.destinationStop, isBoarding: false),
        const SizedBox(height: 4),
        Text(
          leg.observedServiceCount > 0
              ? '${leg.observedServiceCount} observed service(s) on this route (single-date observations)'
              : 'No observed services recorded for this route yet',
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }
}

class _StopLine extends StatelessWidget {
  const _StopLine({required this.stop, required this.isBoarding});

  final JourneyStop stop;
  final bool isBoarding;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(isBoarding ? Icons.play_arrow : Icons.stop_circle_outlined,
            size: 18),
        const SizedBox(width: 8),
        Expanded(child: Text(stop.stopName ?? stop.stopId)),
        if (stop.coordinateStatus != null)
          CoordinateStatusChip(status: stop.coordinateStatus),
      ],
    );
  }
}
