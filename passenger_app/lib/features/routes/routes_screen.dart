import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/data/demo_data.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../../core/design_system/app_motion.dart';
import 'route_detail_screen.dart';

class RoutesScreen extends StatefulWidget {
  const RoutesScreen({super.key, this.embedded = false});
  final bool embedded;
  @override
  State<RoutesScreen> createState() => _RoutesScreenState();
}

class _RoutesScreenState extends State<RoutesScreen> {
  final _ctrl = TextEditingController();
  String _q = '';
  bool _loading = true;
  List<DemoRoute> _routes = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    final repo = context.read<DemoRepository>();
    await Future<void>.delayed(const Duration(milliseconds: 350));
    final routes = repo.searchRoutes(_q);
    if (!mounted) return;
    setState(() { _routes = routes; _loading = false; });
  }

  @override
  void dispose() { _ctrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final body = Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(AppSpacing.page),
          child: TextField(
            controller: _ctrl,
            decoration: InputDecoration(
              labelText: 'Search routes',
              hintText: 'Route name, place, or code',
              prefixIcon: const Icon(Icons.search),
              suffixIcon: _ctrl.text.isEmpty ? null : IconButton(icon: const Icon(Icons.clear), onPressed: () { _ctrl.clear(); setState(() => _q=''); _load(); }),
            ),
            onChanged: (v) { setState(() => _q = v); },
            onSubmitted: (_) => _load(),
          ),
        ),
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: AppSpacing.md),
          child: StatusBanner(message: 'Demo route records for UI review. Not live schedules or official availability.', icon: Icons.info_outline),
        ),
        const SizedBox(height: AppSpacing.sm),
        Expanded(
          child: AnimatedSwitcher(
            duration: AppMotion.duration(context, AppMotion.normal),
            switchInCurve: AppMotion.enter,
            switchOutCurve: AppMotion.exit,
            child: _loading
                ? const SkeletonList(key: ValueKey('loading'))
                : _routes.isEmpty
                    ? const EmptyView(key: ValueKey('empty'), icon: Icons.alt_route, title: 'No routes found', message: 'Try a different search term.')
                    : RefreshIndicator(
                        key: ValueKey('routes-${_routes.length}-$_q'),
                        onRefresh: _load,
                        child: ListView.separated(
                          padding: const EdgeInsets.all(AppSpacing.page),
                          itemCount: _routes.length,
                          separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.sm),
                          itemBuilder: (context, i) {
                            final r = _routes[i];
                            return StaggeredReveal(
                              index: i,
                              child: Card(child: ListTile(
                                leading: CircleAvatar(backgroundColor: Theme.of(context).colorScheme.primary.withOpacity(0.1), child: Icon(Icons.directions_bus, color: Theme.of(context).colorScheme.primary)),
                                title: Text(r.name),
                                subtitle: Text('${r.origin} → ${r.destination}\n${r.type ?? 'Route'} • ${r.distanceKm?.toStringAsFixed(0) ?? '-'} km • ${r.stops.length} stops'),
                                isThreeLine: true,
                                trailing: const Icon(Icons.chevron_right),
                                onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => RouteDetailScreen(routeId: r.id))),
                              )),
                            );
                          },
                        ),
                      ),
          ),
        ),
      ],
    );
    if (widget.embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('Routes')), body: AppPage(child: body));
  }
}
