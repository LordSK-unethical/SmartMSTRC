import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../../core/design_system/app_motion.dart';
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
  @override
  void dispose() { _ctrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final repo = context.read<DemoRepository>();
    final stops = repo.searchStops(_q);
    final body = Column(children: [
      Padding(
        padding: const EdgeInsets.all(AppSpacing.page),
        child: TextField(
          controller: _ctrl,
          decoration: InputDecoration(
            labelText: 'Search stops',
            hintText: 'Stop name or district',
            prefixIcon: const Icon(Icons.search),
            suffixIcon: _ctrl.text.isEmpty ? null : IconButton(icon: const Icon(Icons.clear), onPressed: () { _ctrl.clear(); setState(() => _q = ''); }),
          ),
          onChanged: (v) => setState(() => _q = v),
        ),
      ),
      Expanded(
        child: AnimatedSwitcher(
          duration: AppMotion.duration(context, AppMotion.normal),
          switchInCurve: AppMotion.enter,
          switchOutCurve: AppMotion.exit,
          child: stops.isEmpty
              ? const EmptyView(key: ValueKey('empty'), icon: Icons.location_off_outlined, title: 'No stops found', message: 'Try a different name or district.')
              : ListView.separated(
                  key: ValueKey('stops-${stops.length}-$_q'),
                  padding: const EdgeInsets.fromLTRB(AppSpacing.md, 0, AppSpacing.md, AppSpacing.md),
                  itemCount: stops.length,
                  separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.xs),
                  itemBuilder: (context, i) {
                    final s = stops[i];
                    return StaggeredReveal(
                      index: i,
                      child: Card(child: ListTile(
                        leading: Icon(Icons.location_on_outlined, color: Theme.of(context).colorScheme.primary),
                        title: Text(s.name),
                        subtitle: Text([s.district, s.type, '${s.routes.length} route(s)'].whereType<String>().where((e) => e.isNotEmpty).join(' • ')),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => StopDetailScreen(stopId: s.id, stopName: s.name))),
                      )),
                    );
                  },
                ),
        ),
      ),
    ]);
    if (widget.embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('Stops')), body: AppPage(child: body));
  }
}
