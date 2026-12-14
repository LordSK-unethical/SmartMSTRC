import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../auth/login_screen.dart';
import '../routes/route_detail_screen.dart';

class JourneyDetailScreen extends StatelessWidget {
  const JourneyDetailScreen({super.key, required this.from, required this.to, required this.plan});

  final String from;
  final String to;
  final JourneyPlan plan;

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
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('$from → $to', style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: AppSpacing.xs),
                  Text(
                    plan.isDirect
                        ? 'Direct journey'
                        : '1 transfer • change at ${plan.transferStop?.displayName ?? 'transfer stop'}',
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant),
                  ),
                ]),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            const StatusBanner(
              message: 'Schedules, seat availability and live status are not available. Fares appear only where the backend recorded one for that stop pair.',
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
                        label: Text('Transfer at ${plan.legs[i].boardingStop.displayName}'),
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
            Text('Estimated headcount', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            _DemoHeadcountPreview(routeId: plan.legs.isNotEmpty ? plan.legs.first.routeId : ''),
            const SizedBox(height: AppSpacing.md),
            const Card(
              child: Column(children: [
                _InfoRow(label: 'Departure time', value: 'Not recorded'),
                Divider(height: 1),
                _InfoRow(label: 'Seat availability', value: 'Not available'),
                Divider(height: 1),
                _InfoRow(label: 'Live status', value: 'Not connected'),
              ]),
            ),
          ],
        ),
      ),
    );
  }
}

class _LegCard extends StatelessWidget {
  const _LegCard({required this.leg, required this.index});

  final JourneyLeg leg;
  final int index;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.page),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            CircleAvatar(
              radius: 14,
              backgroundColor: scheme.primary.withOpacity(0.12),
              child: Text('$index', style: TextStyle(color: scheme.primary, fontWeight: FontWeight.w700, fontSize: 12)),
            ),
            const SizedBox(width: AppSpacing.sm),
            Expanded(child: Text(leg.title, style: Theme.of(context).textTheme.titleSmall)),
            TextButton(
              onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => RouteDetailScreen(routeId: leg.routeId))),
              child: const Text('Route'),
            ),
          ]),
          const SizedBox(height: AppSpacing.sm),
          _StopRow(label: leg.boardingStop.displayName, tag: 'Board', color: scheme.secondary, icon: Icons.trip_origin),
          if (leg.intermediateStops.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(left: 9, bottom: 8),
              child: Text('${leg.intermediateStops.length} intermediate stop${leg.intermediateStops.length == 1 ? '' : 's'}',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
            ),
          _StopRow(label: leg.destinationStop.displayName, tag: 'Alight', color: scheme.error, icon: Icons.location_on),
          const SizedBox(height: AppSpacing.xs),
          Text('Observed services on record: ${leg.observedServiceCount}',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
          const SizedBox(height: AppSpacing.sm),
          _LegFares(leg: leg),
        ]),
      ),
    );
  }
}

class _StopRow extends StatelessWidget {
  const _StopRow({required this.label, required this.tag, required this.color, required this.icon});

  final String label;
  final String tag;
  final Color color;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(children: [
        Icon(icon, size: 18, color: color),
        const SizedBox(width: AppSpacing.sm),
        Expanded(child: Text(label, style: const TextStyle(fontWeight: FontWeight.w600))),
        Text(tag, style: TextStyle(fontSize: 11, color: color, fontWeight: FontWeight.w600)),
      ]),
    );
  }
}

/// Observed fares for one leg. Matches the exact stop pair; the backend filters
/// by names, so stop IDs are checked here as well.
class _LegFares extends StatefulWidget {
  const _LegFares({required this.leg});

  final JourneyLeg leg;

  @override
  State<_LegFares> createState() => _LegFaresState();
}

class _LegFaresState extends State<_LegFares> {
  bool _loading = true;
  String? _error;
  List<FareSummary> _fares = const [];
  final Set<String> _issuing = {};

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final boarding = widget.leg.boardingStop;
    final destination = widget.leg.destinationStop;
    final boardingName = boarding.stopName?.trim() ?? '';
    final destinationName = destination.stopName?.trim() ?? '';
    if (boardingName.isEmpty || destinationName.isEmpty) {
      setState(() {
        _loading = false;
        _fares = const [];
      });
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final fares = await context.read<ApiRepository>().listFares(
            routeId: widget.leg.routeId,
            origin: boardingName,
            destination: destinationName,
          );
      if (!mounted) return;
      setState(() {
        _fares = fares
            .where((f) => f.originStopId == boarding.stopId && f.destinationStopId == destination.stopId)
            .toList();
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e is ApiException ? e.userMessage : 'Could not load fares.';
      });
    }
  }

  Future<void> _issue(FareSummary fare) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Create ticket record?'),
        content: const Text(
          'This creates a ticket record priced from the observed fare for this leg. '
          'No payment is taken and no seat is reserved.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Create record')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _issuing.add(fare.fareId));
    try {
      final ticket = await context.read<ApiRepository>().issueTicket(fareId: fare.fareId);
      if (!mounted) return;
      context.read<AppState>().markTicketsChanged();
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text('Ticket record ${ticket.ticketId} created. No payment was taken.'),
      ));
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(e is ApiException ? e.userMessage : 'Could not create the ticket record.'),
      ));
    } finally {
      if (mounted) setState(() => _issuing.remove(fare.fareId));
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final signedIn = context.watch<AppState>().signedIn;
    if (_loading) {
      return const Padding(
        padding: EdgeInsets.all(AppSpacing.sm),
        child: Center(child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))),
      );
    }
    if (_error != null) {
      return Row(children: [
        Expanded(child: Text(_error!, style: TextStyle(color: scheme.error))),
        TextButton(onPressed: _load, child: const Text('Retry')),
      ]);
    }
    if (_fares.isEmpty) {
      return Text('No observed fare recorded for this stop pair. Fares are not estimated.',
          style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant));
    }
    return Column(children: [
      for (final fare in _fares)
        ListTile(
          contentPadding: EdgeInsets.zero,
          dense: true,
          leading: const Icon(Icons.payments_outlined),
          title: Text('Adult fare: ${fare.adultFareLabel}'),
          subtitle: Text([
            if (fare.observationDate != null) 'Observed ${fare.observationDate}',
            if (fare.busType != null && fare.busType!.isNotEmpty) fare.busType!,
          ].join(' • ')),
          trailing: signedIn
              ? TextButton(
                  onPressed: _issuing.contains(fare.fareId) ? null : () => _issue(fare),
                  child: Text(_issuing.contains(fare.fareId) ? 'Creating…' : 'Create record'),
                )
              : TextButton(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LoginScreen())),
                  child: const Text('Sign in'),
                ),
        ),
    ]);
  }
}

/// Simulated demo headcount preview for the first leg's route.
///
/// The backend associates a fixed demo snapshot with the route explicitly
/// (demo-preview endpoint) and marks it `is_demo`. This card is independent
/// of the fares above: if it fails to load, the rest of the journey details
/// remain fully usable.
class _DemoHeadcountPreview extends StatefulWidget {
  const _DemoHeadcountPreview({required this.routeId});

  final String routeId;

  @override
  State<_DemoHeadcountPreview> createState() => _DemoHeadcountPreviewState();
}

class _DemoHeadcountPreviewState extends State<_DemoHeadcountPreview> {
  bool _loading = true;
  String? _error;
  HeadcountSnapshot? _headcount;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (widget.routeId.trim().isEmpty) {
      setState(() {
        _loading = false;
        _headcount = null;
      });
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final headcount = await context.read<ApiRepository>().getDemoHeadcountPreview(widget.routeId);
      if (!mounted) return;
      setState(() {
        _headcount = headcount;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e is ApiException ? e.userMessage : 'Could not load the headcount preview.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    if (_loading) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(AppSpacing.page),
          child: Center(child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))),
        ),
      );
    }
    if (_error != null) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.page),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Row(children: [
              Icon(Icons.groups_outlined, color: scheme.onSurfaceVariant),
              const SizedBox(width: AppSpacing.sm),
              const Expanded(child: Text('Headcount preview unavailable', style: TextStyle(fontWeight: FontWeight.w600))),
            ]),
            const SizedBox(height: AppSpacing.xs),
            Align(
              alignment: Alignment.centerLeft,
              child: Text(_error!, style: TextStyle(color: scheme.onSurfaceVariant)),
            ),
            const SizedBox(height: AppSpacing.sm),
            Align(
              alignment: Alignment.centerLeft,
              child: OutlinedButton(onPressed: _load, child: const Text('Retry')),
            ),
          ]),
        ),
      );
    }
    final headcount = _headcount;
    if (headcount == null) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(AppSpacing.page),
          child: Text('No headcount preview is available for this journey.'),
        ),
      );
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.page),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(Icons.groups_outlined, color: scheme.primary),
            const SizedBox(width: AppSpacing.sm),
            const Expanded(child: Text('Demo preview for this route', style: TextStyle(fontWeight: FontWeight.w600))),
            if (headcount.isDemo) const DemoBadge(label: 'DEMO'),
          ]),
          const SizedBox(height: AppSpacing.md),
          _InfoRow(label: 'Estimated passengers aboard', value: '${headcount.passengersOnboard}'),
          const Divider(height: 1),
          _InfoRow(label: 'Vehicle capacity', value: '${headcount.vehicleCapacity}'),
          const Divider(height: 1),
          _InfoRow(
            label: 'Occupancy',
            value: '${headcount.occupancyPercentage.toStringAsFixed(1)}%',
          ),
          const SizedBox(height: AppSpacing.xs),
          ClipRRect(
            borderRadius: BorderRadius.circular(AppRadii.pill),
            child: LinearProgressIndicator(
              value: headcount.occupancyFraction,
              minHeight: 6,
              backgroundColor: scheme.surfaceContainerHighest,
              color: scheme.primary,
            ),
          ),
          const Divider(height: 1),
          _InfoRow(label: 'Crowding', value: headcount.crowdingLabel),
          const Divider(height: 1),
          _InfoRow(label: 'Last updated', value: headcount.updatedDateLabel),
          const SizedBox(height: AppSpacing.sm),
          Text(
            headcount.isDemo
                ? 'Demonstration preview only — simulated data, not a real bus. '
                    'The estimated aboard count is not seat availability.'
                : 'Estimated aboard count. This is not confirmed seat availability.',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant),
          ),
        ]),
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
      child: Row(children: [
        Expanded(child: Text(label)),
        Flexible(child: Text(value, textAlign: TextAlign.right, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant))),
      ]),
    );
  }
}
