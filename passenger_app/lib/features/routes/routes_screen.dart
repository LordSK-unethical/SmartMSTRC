import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_motion.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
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
  String? _error;
  List<RouteSummary> _routes = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final api = context.read<ApiRepository>();
      final routes = await api.listRoutes(search: _q);
      if (!mounted) return;
      setState(() { _routes = routes; _loading = false; });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e is ApiException ? e.userMessage : 'Could not load routes.';
      });
    }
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
            onChanged: (v) => setState(() => _q = v),
            onSubmitted: (_) => _load(),
            textInputAction: TextInputAction.search,
          ),
        ),
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: AppSpacing.md),
          child: StatusBanner(message: 'Route data loaded from the Smart MSRTC backend. Missing fields are shown as not available.', icon: Icons.info_outline),
        ),
        const SizedBox(height: AppSpacing.sm),
        Expanded(
          child: AnimatedSwitcher(
            duration: AppMotion.duration(context, AppMotion.normal),
            switchInCurve: AppMotion.enter,
            switchOutCurve: AppMotion.exit,
            child: _loading
                ? const SkeletonList(key: ValueKey('loading'))
                : _error != null
                    ? _ErrorState(key: const ValueKey('error'), message: _error!, onRetry: _load)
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
                                final subtitle = [
                                  '${r.origin} → ${r.destination}',
                                  [
                                    if (r.routeType != null && r.routeType!.isNotEmpty) r.routeType,
                                    if (r.routeDistanceKm != null) '${r.routeDistanceKm!.toStringAsFixed(0)} km',
                                    if (r.stopCount != null) '${r.stopCount} stops',
                                  ].whereType<String>().join(' • '),
                                ].where((e) => e.isNotEmpty).join('\n');
                                return StaggeredReveal(
                                  index: i,
                                  child: Card(child: ListTile(
                                    leading: CircleAvatar(backgroundColor: Theme.of(context).colorScheme.primary.withOpacity(0.1), child: Icon(Icons.directions_bus, color: Theme.of(context).colorScheme.primary)),
                                    title: Text(r.title),
                                    subtitle: Text(subtitle),
                                    isThreeLine: true,
                                    trailing: const Icon(Icons.chevron_right),
                                    onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => RouteDetailScreen(routeId: r.routeId, initial: r))),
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

class _ErrorState extends StatelessWidget {
  const _ErrorState({super.key, required this.message, required this.onRetry});
  final String message;
  final VoidCallback onRetry;
  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.xl),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Icon(Icons.cloud_off_outlined, size: 48, color: Theme.of(context).colorScheme.outline),
          const SizedBox(height: AppSpacing.md),
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: AppSpacing.md),
          FilledButton.icon(onPressed: onRetry, icon: const Icon(Icons.refresh), label: const Text('Retry')),
        ]),
      ),
    );
  }
}
