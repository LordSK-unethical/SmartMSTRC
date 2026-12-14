import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_motion.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import 'journey_detail_screen.dart';

/// Journey options from `GET /journeys`: direct plans first, then one-transfer plans.
class JourneyResultsScreen extends StatefulWidget {
  const JourneyResultsScreen({super.key, required this.from, required this.to});

  final String from;
  final String to;

  @override
  State<JourneyResultsScreen> createState() => _JourneyResultsScreenState();
}

class _JourneyResultsScreenState extends State<JourneyResultsScreen> {
  bool _loading = true;
  String? _error;
  String _filter = 'all';
  JourneysData? _data;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await context
          .read<ApiRepository>()
          .planJourneys(from: widget.from, to: widget.to, legs: 2, limit: 10);
      if (!mounted) return;
      setState(() {
        _data = data;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _data = null;
        _error = e is ApiException ? e.userMessage : 'Could not load journeys.';
      });
    }
  }

  List<JourneyPlan> get _filtered {
    final plans = _data?.results ?? const <JourneyPlan>[];
    return plans.where((p) {
      if (_filter == 'direct') return p.isDirect;
      if (_filter == 'transfer') return !p.isDirect;
      return true;
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final plans = _filtered;

    return Scaffold(
      appBar: AppBar(title: const Text('Journey options')),
      body: AppPage(
        child: Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, 0),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('${widget.from} → ${widget.to}', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: AppSpacing.xs),
              const StatusBanner(
                message: 'Results come from backend route and stop data. Schedules, seat availability and live status are not shown.',
                icon: Icons.info_outline,
              ),
              const SizedBox(height: AppSpacing.sm),
              Wrap(spacing: AppSpacing.xs, children: [
                ChoiceChip(label: const Text('All'), selected: _filter == 'all', onSelected: (_) => setState(() => _filter = 'all')),
                ChoiceChip(label: const Text('Direct'), selected: _filter == 'direct', onSelected: (_) => setState(() => _filter = 'direct')),
                ChoiceChip(label: const Text('1 transfer'), selected: _filter == 'transfer', onSelected: (_) => setState(() => _filter = 'transfer')),
              ]),
            ]),
          ),
          Expanded(
            child: AnimatedSwitcher(
              duration: AppMotion.duration(context, AppMotion.normal),
              switchInCurve: AppMotion.enter,
              switchOutCurve: AppMotion.exit,
              child: _loading
                  ? const SkeletonList(key: ValueKey('loading'))
                  : _error != null
                      ? Center(
                          key: const ValueKey('error'),
                          child: Padding(
                            padding: const EdgeInsets.all(AppSpacing.xl),
                            child: Column(mainAxisSize: MainAxisSize.min, children: [
                              Icon(Icons.cloud_off_outlined, size: 48, color: scheme.outline),
                              const SizedBox(height: AppSpacing.md),
                              Text(_error!, textAlign: TextAlign.center),
                              const SizedBox(height: AppSpacing.md),
                              FilledButton(onPressed: _load, child: const Text('Retry')),
                            ]),
                          ),
                        )
                      : plans.isEmpty
                          ? EmptyView(
                              key: const ValueKey('empty'),
                              icon: Icons.route_outlined,
                              title: _data?.results.isEmpty == true ? 'No journey found' : 'No journeys for this filter',
                              message: _data?.results.isEmpty == true
                                  ? (_data?.note ?? 'No direct or one-transfer journey was found for this pair.')
                                  : 'Choose "All" to see every journey option.',
                              actionLabel: 'Change search',
                              onAction: () => Navigator.of(context).pop(),
                            )
                          : RefreshIndicator(
                              key: ValueKey('results-${plans.length}-$_filter'),
                              onRefresh: _load,
                              child: ListView.separated(
                                padding: const EdgeInsets.all(AppSpacing.page),
                                itemCount: plans.length,
                                separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.sm),
                                itemBuilder: (context, i) {
                                  final plan = plans[i];
                                  return StaggeredReveal(
                                    index: i,
                                    child: _JourneyCard(
                                      plan: plan,
                                      onTap: () => Navigator.of(context).push(MaterialPageRoute(
                                        builder: (_) => JourneyDetailScreen(from: widget.from, to: widget.to, plan: plan),
                                      )),
                                    ),
                                  );
                                },
                              ),
                            ),
            ),
          ),
        ]),
      ),
    );
  }
}

class _JourneyCard extends StatelessWidget {
  const _JourneyCard({required this.plan, required this.onTap});

  final JourneyPlan plan;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final first = plan.legs.first;
    final last = plan.legs.last;
    final transfer = plan.transferStop;
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(AppRadii.card),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.page),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Icon(plan.isDirect ? Icons.directions_bus : Icons.swap_horiz, color: scheme.primary),
              const SizedBox(width: AppSpacing.xs),
              Expanded(child: Text(plan.isDirect ? 'Direct journey' : '1 transfer', style: Theme.of(context).textTheme.titleMedium)),
            ]),
            const SizedBox(height: AppSpacing.sm),
            Text('${first.boardingStop.displayName} → ${last.destinationStop.displayName}', style: Theme.of(context).textTheme.bodyLarge),
            const SizedBox(height: AppSpacing.xs),
            Wrap(spacing: AppSpacing.xs, runSpacing: AppSpacing.xs, children: [
              _meta(context, Icons.route, '${plan.legCount} leg${plan.legCount == 1 ? '' : 's'}'),
              _meta(context, Icons.signpost_outlined, plan.isDirect ? first.title : 'Via ${transfer?.displayName ?? 'transfer stop'}'),
              _meta(context, Icons.schedule, 'Time not recorded'),
            ]),
            const SizedBox(height: AppSpacing.xs),
            Row(children: [
              Expanded(
                child: Text('Fares: see details', style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant, fontStyle: FontStyle.italic)),
              ),
              Text('View details', style: TextStyle(color: scheme.primary, fontWeight: FontWeight.w600)),
              Icon(Icons.chevron_right, color: scheme.primary),
            ]),
          ]),
        ),
      ),
    );
  }

  Widget _meta(BuildContext context, IconData icon, String text) {
    final scheme = Theme.of(context).colorScheme;
    return Row(mainAxisSize: MainAxisSize.min, children: [
      Icon(icon, size: 14, color: scheme.onSurfaceVariant),
      const SizedBox(width: 4),
      Flexible(child: Text(text, style: TextStyle(fontSize: 12, color: scheme.onSurfaceVariant))),
    ]);
  }
}
