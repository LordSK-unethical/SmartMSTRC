import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_motion.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import 'stop_detail_screen.dart';

class StopsScreen extends StatefulWidget {
  const StopsScreen({super.key, this.embedded = false});
  final bool embedded;
  @override
  State<StopsScreen> createState() => _StopsScreenState();
}

class _StopsScreenState extends State<StopsScreen> {
  final _ctrl = TextEditingController();
  String _q = '';
  bool _loading = true;
  String? _error;
  List<StopSummary> _stops = const [];

  @override
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final api = context.read<ApiRepository>();
      final stops = _q.trim().isEmpty ? await api.listStops() : await api.searchStops(_q.trim());
      if (!mounted) return;
      setState(() { _stops = stops; _loading = false; });
    } catch (e) {
      if (!mounted) return;
      setState(() { _loading = false; _error = e is ApiException ? e.userMessage : 'Could not load stops.'; });
    }
  }

  @override
  void dispose() { _ctrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final body = Column(children: [
      Padding(
        padding: const EdgeInsets.all(AppSpacing.page),
        child: TextField(
          controller: _ctrl,
          decoration: InputDecoration(
            labelText: 'Search stops',
            hintText: 'Stop name or place',
            prefixIcon: const Icon(Icons.search),
            suffixIcon: _ctrl.text.isEmpty ? null : IconButton(icon: const Icon(Icons.clear), onPressed: () { _ctrl.clear(); setState(() => _q = ''); _load(); }),
          ),
          onChanged: (v) => setState(() => _q = v),
          onSubmitted: (_) => _load(),
          textInputAction: TextInputAction.search,
        ),
      ),
      Expanded(
        child: AnimatedSwitcher(
          duration: AppMotion.duration(context, AppMotion.normal),
          switchInCurve: AppMotion.enter,
          switchOutCurve: AppMotion.exit,
          child: _loading
              ? const SkeletonList(key: ValueKey('loading'))
              : _error != null
                  ? Center(key: const ValueKey('error'), child: Padding(padding: const EdgeInsets.all(AppSpacing.xl), child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.cloud_off_outlined, size: 48, color: Theme.of(context).colorScheme.outline), const SizedBox(height: AppSpacing.md), Text(_error!, textAlign: TextAlign.center), const SizedBox(height: AppSpacing.md), FilledButton(onPressed: _load, child: const Text('Retry'))])))
                  : _stops.isEmpty
                      ? const EmptyView(key: ValueKey('empty'), icon: Icons.location_off_outlined, title: 'No stops found', message: 'Try a different name.')
                      : RefreshIndicator(
                          key: ValueKey('stops-${_stops.length}-$_q'),
                          onRefresh: _load,
                          child: ListView.separated(
                            padding: const EdgeInsets.fromLTRB(AppSpacing.md, 0, AppSpacing.md, AppSpacing.md),
                            itemCount: _stops.length,
                            separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.xs),
                            itemBuilder: (context, i) {
                              final s = _stops[i];
                              final subtitle = [s.district, s.stopType].whereType<String>().where((e) => e.isNotEmpty).join(' • ');
                              return StaggeredReveal(
                                index: i,
                                child: Card(child: ListTile(
                                  leading: Icon(Icons.location_on_outlined, color: Theme.of(context).colorScheme.primary),
                                  title: Text(s.displayName),
                                  subtitle: Text(subtitle.isEmpty ? 'Maharashtra' : subtitle),
                                  trailing: const Icon(Icons.chevron_right),
                                  onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: s.stopId, stopName: s.displayName))),
                                )),
                              );
                            },
                          ),
                        ),
        ),
      ),
    ]);
    if (widget.embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('Stops')), body: AppPage(child: body));
  }
}
