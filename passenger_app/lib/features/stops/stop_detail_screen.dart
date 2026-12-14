import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../journeys/journey_results_screen.dart';
import '../journeys/location_picker_screen.dart';

class StopDetailScreen extends StatefulWidget {
  const StopDetailScreen({super.key, this.stopId, this.stopName});
  final String? stopId;
  final String? stopName;
  @override
  State<StopDetailScreen> createState() => _StopDetailScreenState();
}

class _StopDetailScreenState extends State<StopDetailScreen> {
  StopDetail? _stop;
  bool _loading = true;
  String? _error;

  @override
  void initState() { super.initState(); _load(); }

  Future<void> _load() async {
    if (widget.stopId == null || widget.stopId!.isEmpty) {
      setState(() { _loading = false; _stop = null; });
      return;
    }
    setState(() { _loading = true; _error = null; });
    try {
      final stop = await context.read<ApiRepository>().getStop(widget.stopId!);
      if (!mounted) return;
      setState(() { _stop = stop; _loading = false; });
    } catch (e) {
      if (!mounted) return;
      setState(() { _loading = false; _error = e is ApiException ? e.userMessage : 'Could not load stop.'; });
    }
  }

  Future<void> _planFromHere(String originName) async {
    final destination = await Navigator.of(context).push<StopSummary>(
      MaterialPageRoute(builder: (_) => const LocationPickerScreen(title: 'Select destination')),
    );
    if (destination == null || !mounted) return;
    Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => JourneyResultsScreen(from: originName, to: destination.displayName),
    ));
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final name = _stop?.displayName ?? widget.stopName ?? 'Stop';
    return Scaffold(
      appBar: AppBar(title: const Text('Stop details')),
      body: AppPage(
        child: _loading
            ? const SkeletonList()
            : _error != null
                ? Center(child: Padding(padding: const EdgeInsets.all(AppSpacing.xl), child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.cloud_off_outlined, size: 48, color: scheme.outline), const SizedBox(height: AppSpacing.md), Text(_error!, textAlign: TextAlign.center), const SizedBox(height: AppSpacing.md), FilledButton(onPressed: _load, child: const Text('Retry'))])))
                : ListView(
                    padding: const EdgeInsets.all(AppSpacing.page),
                    children: [
                      Card(child: Padding(padding: const EdgeInsets.all(AppSpacing.page), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Row(children: [Icon(Icons.location_on, color: scheme.primary), const SizedBox(width: AppSpacing.xs), Expanded(child: Text(name, style: Theme.of(context).textTheme.titleLarge))]),
                        if (_stop?.nameMr != null) Padding(padding: const EdgeInsets.only(top: 4), child: Text(_stop!.nameMr!, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant))),
                        const SizedBox(height: AppSpacing.sm),
                        Wrap(spacing: 8, runSpacing: 8, children: [
                          if (_stop?.stopType != null) Chip(label: Text(_stop!.stopType!)),
                          if (_stop?.district != null) Chip(label: Text(_stop!.district!)),
                          Chip(label: Text(_stop?.coordinateStatus ?? 'Coordinate status unknown')),
                        ]),
                      ]))),
                      const SizedBox(height: AppSpacing.md),
                      Card(child: Column(children: [
                        _row(context, 'District', _stop?.district),
                        const Divider(height: 1),
                        _row(context, 'Taluka', _stop?.taluka),
                        const Divider(height: 1),
                        _row(context, 'State', _stop?.state),
                        const Divider(height: 1),
                        _row(context, 'Coordinate status', _stop?.coordinateStatus),
                        const Divider(height: 1),
                        _row(context, 'Coordinates', (_stop?.hasCoordinates == true && _stop?.latitude != null) ? '${_stop!.latitude}, ${_stop!.longitude}' : 'Not available'),
                      ])),
                      const SizedBox(height: AppSpacing.md),
                      const StatusBanner(message: 'Stop details loaded from backend. Routes-serving-this-stop is not exposed as a dedicated endpoint; use route/stop search.', icon: Icons.info_outline),
                      const SizedBox(height: AppSpacing.md),
                      FilledButton.icon(
                        icon: const Icon(Icons.directions),
                        label: const Text('Plan journey from here'),
                        onPressed: _stop?.hasName == true ? () => _planFromHere(_stop!.name!) : null,
                      ),
                    ],
                  ),
      ),
    );
  }

  Widget _row(BuildContext context, String label, String? value) => Padding(padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: 14), child: Row(children: [Expanded(child: Text(label)), Text(value?.isNotEmpty == true ? value! : 'Not available', style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant))]));
}
