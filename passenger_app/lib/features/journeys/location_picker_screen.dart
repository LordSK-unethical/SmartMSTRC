import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/data/demo_data.dart';
import '../../prototype/repositories/demo_repository.dart';
import '../../shared/widgets/common_widgets.dart';

class LocationPickerScreen extends StatefulWidget {
  const LocationPickerScreen({super.key, required this.title, this.initialQuery = ''});
  final String title;
  final String initialQuery;

  @override
  State<LocationPickerScreen> createState() => _LocationPickerScreenState();
}

class _LocationPickerScreenState extends State<LocationPickerScreen> {
  late final TextEditingController _ctrl = TextEditingController(text: widget.initialQuery);
  String _q = '';

  @override
  void initState() {
    super.initState();
    _q = widget.initialQuery;
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final repo = context.read<DemoRepository>();
    final results = repo.searchStops(_q);
    final recent = DemoData.stops.take(4).toList();
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title),
        actions: [
          if (_ctrl.text.isNotEmpty)
            IconButton(
              tooltip: 'Clear',
              icon: const Icon(Icons.clear),
              onPressed: () => setState(() { _ctrl.clear(); _q = ''; }),
            )
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(AppSpacing.page),
            child: TextField(
              controller: _ctrl,
              autofocus: true,
              decoration: const InputDecoration(
                labelText: 'Search stop or place',
                hintText: 'e.g. Pune Swargate',
                prefixIcon: Icon(Icons.search),
              ),
              onChanged: (v) => setState(() => _q = v),
            ),
          ),
          if (_q.trim().isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
              child: Align(
                alignment: Alignment.centerLeft,
                child: Text('Suggested stops', style: Theme.of(context).textTheme.titleSmall),
              ),
            ),
          Expanded(
            child: _q.trim().isEmpty
                ? ListView(
                    children: [
                      for (final s in recent)
                        ListTile(
                          leading: Icon(Icons.history, color: scheme.onSurfaceVariant),
                          title: Text(s.name),
                          subtitle: Text(s.subtitle.isEmpty ? 'Maharashtra' : s.subtitle),
                          onTap: () => Navigator.of(context).pop(s),
                        ),
                      const Padding(
                        padding: EdgeInsets.all(AppSpacing.md),
                        child: StatusBanner(
                          message: 'Stop list is local demonstration data for this UI/UX milestone.',
                          icon: Icons.info_outline,
                        ),
                      ),
                    ],
                  )
                : results.isEmpty
                    ? const EmptyView(
                        icon: Icons.search_off,
                        title: 'No matching stop',
                        message: 'Try a different name. This prototype searches local sample stops only.',
                      )
                    : ListView.separated(
                        itemCount: results.length,
                        separatorBuilder: (_, __) => const Divider(height: 1),
                        itemBuilder: (context, i) {
                          final s = results[i];
                          return ListTile(
                            leading: Icon(Icons.location_on_outlined, color: scheme.primary),
                            title: Text(s.name),
                            subtitle: Text(s.subtitle.isEmpty ? 'Maharashtra' : s.subtitle),
                            trailing: s.nameMr != null ? Text(s.nameMr!, style: TextStyle(color: scheme.onSurfaceVariant)) : null,
                            onTap: () => Navigator.of(context).pop(s),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}
