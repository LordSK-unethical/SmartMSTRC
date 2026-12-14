import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';

/// Picks a stop from the backend. Returns the chosen [StopSummary].
///
/// Empty query shows backend stops as suggestions. Typing runs a debounced
/// backend search; only the latest request may update the list.
class LocationPickerScreen extends StatefulWidget {
  const LocationPickerScreen({super.key, required this.title, this.initialQuery = ''});

  final String title;
  final String initialQuery;

  @override
  State<LocationPickerScreen> createState() => _LocationPickerScreenState();
}

class _LocationPickerScreenState extends State<LocationPickerScreen> {
  late final TextEditingController _ctrl = TextEditingController(text: widget.initialQuery);
  Timer? _debounce;
  int _requestId = 0;
  String _query = '';
  bool _loading = true;
  String? _error;
  List<StopSummary> _stops = const [];

  @override
  void initState() {
    super.initState();
    _query = widget.initialQuery.trim();
    _load();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _ctrl.dispose();
    super.dispose();
  }

  void _onChanged(String value) {
    setState(() => _query = value.trim());
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 300), _load);
  }

  void _clear() {
    _ctrl.clear();
    _onChanged('');
  }

  Future<void> _load() async {
    final id = ++_requestId;
    final query = _query;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiRepository>();
      final stops = query.isEmpty
          ? await api.listStops(limit: 8)
          : await api.searchStops(query, limit: 20);
      if (!mounted || id != _requestId) return;
      setState(() {
        _stops = stops.where((s) => s.hasName).toList();
        _loading = false;
      });
    } catch (e) {
      if (!mounted || id != _requestId) return;
      setState(() {
        _stops = const [];
        _loading = false;
        _error = e is ApiException ? e.userMessage : 'Could not load stops.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final showingSuggestions = _query.isEmpty;

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title),
        actions: [
          if (_ctrl.text.isNotEmpty)
            IconButton(
              tooltip: 'Clear',
              icon: const Icon(Icons.clear),
              onPressed: _clear,
            ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(AppSpacing.page),
            child: TextField(
              controller: _ctrl,
              autofocus: true,
              textInputAction: TextInputAction.search,
              decoration: const InputDecoration(
                labelText: 'Search stop or place',
                hintText: 'e.g. Pune Swargate',
                prefixIcon: Icon(Icons.search),
              ),
              onChanged: _onChanged,
              onSubmitted: (_) => _load(),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
            child: Align(
              alignment: Alignment.centerLeft,
              child: Text(
                showingSuggestions ? 'Suggested stops' : 'Matching stops',
                style: Theme.of(context).textTheme.titleSmall,
              ),
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Padding(
                        padding: const EdgeInsets.all(AppSpacing.page),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            StatusBanner(message: _error!, icon: Icons.cloud_off_outlined, color: scheme.error),
                            const SizedBox(height: AppSpacing.sm),
                            OutlinedButton(onPressed: _load, child: const Text('Retry')),
                          ],
                        ),
                      )
                    : _stops.isEmpty
                        ? EmptyView(
                            icon: Icons.search_off,
                            title: showingSuggestions ? 'No stops available' : 'No matching stop',
                            message: showingSuggestions
                                ? 'The backend returned no stops to suggest.'
                                : 'Try a different name or spelling.',
                          )
                        : ListView.separated(
                            itemCount: _stops.length,
                            separatorBuilder: (_, __) => const Divider(height: 1),
                            itemBuilder: (context, i) {
                              final s = _stops[i];
                              final subtitle = [s.district, s.stopType]
                                  .whereType<String>()
                                  .where((e) => e.isNotEmpty)
                                  .join(' • ');
                              return ListTile(
                                leading: Icon(Icons.location_on_outlined, color: scheme.primary),
                                title: Text(s.displayName),
                                subtitle: Text(subtitle.isEmpty ? 'District not recorded' : subtitle),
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
