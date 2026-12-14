import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../stops/stop_detail_screen.dart';

class RouteDetailScreen extends StatefulWidget {
  const RouteDetailScreen({super.key, required this.routeId, this.initial});
  final String routeId;
  final RouteSummary? initial;
  @override
  State<RouteDetailScreen> createState() => _RouteDetailScreenState();
}

class _RouteDetailScreenState extends State<RouteDetailScreen> {
  RouteDetail? _route;
  List<RouteStopItem> _stops = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final api = context.read<ApiRepository>();
      final results = await Future.wait([
        api.getRoute(widget.routeId),
        api.getRouteStops(widget.routeId),
      ]);
      if (!mounted) return;
      setState(() {
        _route = results[0] as RouteDetail;
        _stops = results[1] as List<RouteStopItem>;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() { _loading = false; _error = e is ApiException ? e.userMessage : 'Could not load route.'; });
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final title = _route?.title ?? widget.initial?.title ?? 'Route details';
    return Scaffold(
      appBar: AppBar(title: const Text('Route details')),
      body: AppPage(
        child: _loading
            ? const SkeletonList()
            : _error != null
                ? Center(child: Padding(padding: const EdgeInsets.all(AppSpacing.xl), child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.cloud_off_outlined, size: 48, color: scheme.outline), const SizedBox(height: AppSpacing.md), Text(_error!, textAlign: TextAlign.center), const SizedBox(height: AppSpacing.md), FilledButton(onPressed: _load, child: const Text('Retry'))])))
                : ListView(
                    padding: const EdgeInsets.all(AppSpacing.page),
                    children: [
                      Card(child: Padding(padding: const EdgeInsets.all(AppSpacing.page), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Text(title, style: Theme.of(context).textTheme.titleLarge),
                        const SizedBox(height: AppSpacing.xs),
                        Text('${_route?.origin ?? widget.initial?.origin ?? '-'} → ${_route?.destination ?? widget.initial?.destination ?? '-'}', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant)),
                        const SizedBox(height: AppSpacing.sm),
                        Wrap(spacing: 8, runSpacing: 8, children: [
                          if ((_route?.routeType ?? widget.initial?.routeType) != null) _pill(context, Icons.category_outlined, _route?.routeType ?? widget.initial?.routeType ?? ''),
                          _pill(context, Icons.straighten, _route?.routeDistanceKm != null ? '${_route!.routeDistanceKm!.toStringAsFixed(0)} km' : 'Distance not available'),
                          _pill(context, Icons.schedule, (_route?.estimatedDuration?.isNotEmpty == true) ? _route!.estimatedDuration! : 'Duration not available'),
                          _pill(context, Icons.signpost_outlined, '${_stops.isNotEmpty ? _stops.length : (_route?.stopCount ?? 0)} stops'),
                        ]),
                      ]))),
                      const SizedBox(height: AppSpacing.md),
                      const StatusBanner(message: 'Route details from backend. Schedules/fares/live positions are shown only when available; none are fabricated.', icon: Icons.info_outline),
                      const SizedBox(height: AppSpacing.md),
                      Text('Stops (in order)', style: Theme.of(context).textTheme.titleMedium),
                      const SizedBox(height: AppSpacing.sm),
                      Card(child: _stops.isEmpty
                          ? const Padding(padding: EdgeInsets.all(AppSpacing.md), child: Text('Stop sequence not available for this route.'))
                          : Column(children: [
                              for (var i = 0; i < _stops.length; i++) ...[
                                StaggeredReveal(index: i, maxItems: 10, child: ListTile(
                                  leading: CircleAvatar(radius: 14, backgroundColor: (i == 0 || i == _stops.length - 1) ? scheme.primary : scheme.surfaceContainerHighest, child: Text('${_stops[i].stopSequence}', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: (i == 0 || i == _stops.length - 1) ? scheme.onPrimary : scheme.onSurfaceVariant))),
                                  title: Text(_stops[i].displayName),
                                  subtitle: Text(i == 0 ? 'Origin' : i == _stops.length - 1 ? 'Destination' : (_stops[i].district ?? 'Intermediate stop')),
                                  trailing: const Icon(Icons.chevron_right),
                                  onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: _stops[i].stopId, stopName: _stops[i].displayName))),
                                )),
                                if (i != _stops.length - 1) const Divider(height: 1, indent: 56),
                              ],
                            ])),
                      const SizedBox(height: AppSpacing.md),
                      Text('Service information', style: Theme.of(context).textTheme.titleMedium),
                      const SizedBox(height: AppSpacing.sm),
                      Card(child: Column(children: [
                        ListTile(leading: const Icon(Icons.info_outline), title: const Text('Operator / notes'), subtitle: Text(_route?.operator ?? _route?.notes ?? 'Not available')),
                        const Divider(height: 1),
                        const ListTile(leading: Icon(Icons.payments_outlined), title: Text('Fare'), subtitle: Text('Check journey results / fares where observed fare data exists. Not estimated.')),
                        const Divider(height: 1),
                        const ListTile(leading: Icon(Icons.schedule), title: Text('Schedule'), subtitle: Text('Not available / not fabricated.')),
                      ])),
                    ],
                  ),
      ),
    );
  }

  Widget _pill(BuildContext context, IconData icon, String label) {
    final scheme = Theme.of(context).colorScheme;
    return Container(padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6), decoration: BoxDecoration(color: scheme.surfaceContainerHigh, borderRadius: BorderRadius.circular(AppRadii.pill)), child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(icon, size: 14, color: scheme.onSurfaceVariant), const SizedBox(width: 4), Text(label, style: TextStyle(fontSize: 12, color: scheme.onSurfaceVariant))]));
  }
}
