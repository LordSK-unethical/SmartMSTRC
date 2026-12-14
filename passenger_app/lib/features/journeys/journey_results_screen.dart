import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../../core/design_system/app_motion.dart';
import 'journey_detail_screen.dart';

class JourneyResultsScreen extends StatefulWidget {
  const JourneyResultsScreen({super.key, required this.from, required this.to});
  final String from;
  final String to;

  @override
  State<JourneyResultsScreen> createState() => _JourneyResultsScreenState();
}

class _JourneyResultsScreenState extends State<JourneyResultsScreen> {
  bool _loading = true;
  String _filter = 'all'; // all | direct | transfer
  List<DemoJourneyPlan> _plans = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    final repo = context.read<DemoRepository>();
    await Future<void>.delayed(const Duration(milliseconds: 500));
    final plans = repo.planJourney(widget.from, widget.to, maxLegs: 2);
    if (!mounted) return;
    setState(() {
      _plans = plans;
      _loading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final filtered = _plans.where((p) {
      if (_filter == 'direct') return p.isDirect;
      if (_filter == 'transfer') return !p.isDirect;
      return true;
    }).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Journey options')),
      body: AppPage(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, 0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('${widget.from} → ${widget.to}',
                      style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: AppSpacing.xs),
                  const StatusBanner(
                    message: 'Demo results from local sample routes. No official schedules, fares, or seat availability.',
                    icon: Icons.info_outline,
                  ),
                  const SizedBox(height: AppSpacing.sm),
                  Wrap(
                    spacing: AppSpacing.xs,
                    children: [
                      ChoiceChip(
                        label: const Text('All'),
                        selected: _filter == 'all',
                        onSelected: (_) => setState(() => _filter = 'all'),
                      ),
                      ChoiceChip(
                        label: const Text('Direct'),
                        selected: _filter == 'direct',
                        onSelected: (_) => setState(() => _filter = 'direct'),
                      ),
                      ChoiceChip(
                        label: const Text('1 transfer'),
                        selected: _filter == 'transfer',
                        onSelected: (_) => setState(() => _filter = 'transfer'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            Expanded(
              child: AnimatedSwitcher(
                duration: AppMotion.duration(context, AppMotion.normal),
                switchInCurve: AppMotion.enter,
                switchOutCurve: AppMotion.exit,
                child: _loading
                    ? const SkeletonList(key: ValueKey('loading'))
                    : filtered.isEmpty
                        ? EmptyView(
                            key: const ValueKey('empty'),
                            icon: Icons.route_outlined,
                            title: 'No journey found',
                            message:
                                'No direct or one-transfer sample route matches this pair. Try a different origin or destination.',
                            actionLabel: 'Change search',
                            onAction: () => Navigator.of(context).pop(),
                          )
                        : RefreshIndicator(
                            key: ValueKey('results-${filtered.length}-$_filter'),
                            onRefresh: _load,
                            child: ListView.separated(
                              padding: const EdgeInsets.all(AppSpacing.page),
                              itemCount: filtered.length,
                              separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.sm),
                              itemBuilder: (context, i) {
                                final plan = filtered[i];
                                return StaggeredReveal(
                                  index: i,
                                  child: _JourneyCard(plan: plan, onTap: () {
                                    Navigator.of(context).push(MaterialPageRoute(
                                      builder: (_) => JourneyDetailScreen(
                                        from: widget.from,
                                        to: widget.to,
                                        plan: plan,
                                      ),
                                    ));
                                  }),
                                );
                              },
                            ),
                          ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _JourneyCard extends StatelessWidget {
  const _JourneyCard({required this.plan, required this.onTap});
  final DemoJourneyPlan plan;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final first = plan.legs.first;
    final last = plan.legs.last;
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(AppRadii.card),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.page),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(plan.isDirect ? Icons.directions_bus : Icons.swap_horiz,
                      color: scheme.primary),
                  const SizedBox(width: AppSpacing.xs),
                  Expanded(
                    child: Text(
                      plan.isDirect ? 'Direct journey' : '1 transfer',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ),
                  const DemoBadge(label: 'SAMPLE'),
                ],
              ),
              const SizedBox(height: AppSpacing.sm),
              Text('${first.boarding} → ${last.alighting}',
                  style: Theme.of(context).textTheme.bodyLarge),
              const SizedBox(height: AppSpacing.xs),
              Wrap(
                spacing: AppSpacing.xs,
                runSpacing: AppSpacing.xs,
                children: [
                  _meta(context, Icons.route, '${plan.legs.length} leg(s)'),
                  _meta(context, Icons.signpost_outlined,
                      plan.isDirect ? first.route.name : 'Via ${plan.transferStop}'),
                  _meta(context, Icons.schedule, 'Time: not available'),
                ],
              ),
              const SizedBox(height: AppSpacing.xs),
              Row(
                children: [
                  Text('Fare: not available',
                      style: Theme.of(context)
                          .textTheme
                          .bodySmall
                          ?.copyWith(color: scheme.onSurfaceVariant, fontStyle: FontStyle.italic)),
                  const Spacer(),
                  Text('View details',
                      style: TextStyle(color: scheme.primary, fontWeight: FontWeight.w600)),
                  Icon(Icons.chevron_right, color: scheme.primary),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _meta(BuildContext context, IconData icon, String text) {
    final scheme = Theme.of(context).colorScheme;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: scheme.onSurfaceVariant),
        const SizedBox(width: 4),
        Flexible(child: Text(text, style: TextStyle(fontSize: 12, color: scheme.onSurfaceVariant))),
      ],
    );
  }
}
