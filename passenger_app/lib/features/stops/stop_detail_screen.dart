import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../journeys/journey_results_screen.dart';

/// Stop detail backed by GET /stops/{id}, including coordinate provenance.
/// Routes serving a stop are not exposed by the API yet (documented gap);
/// the screen says so instead of approximating by name matching.
class StopDetailScreen extends StatefulWidget {
  const StopDetailScreen({super.key, required this.stopId});

  final String stopId;

  @override
  State<StopDetailScreen> createState() => _StopDetailScreenState();
}

class _StopDetailScreenState extends State<StopDetailScreen> {
  late Future<StopDetail> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<StopDetail> _load() async {
    final api = context.read<ApiClient>();
    final data = await api.get('/stops/${widget.stopId}');
    return StopDetail.fromJson(asMap(data));
  }

  Future<void> _planFromHere(StopDetail stop) async {
    final destination = TextEditingController();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Plan a journey from here'),
        content: TextField(
          controller: destination,
          decoration: const InputDecoration(
            labelText: 'Destination place or stop name',
            prefixIcon: Icon(Icons.flag_outlined),
          ),
          autofocus: true,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Search journeys'),
          ),
        ],
      ),
    );
    if (confirmed != true || destination.text.trim().isEmpty || !mounted) {
      return;
    }
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => JourneyResultsScreen(
          from: stop.displayName,
          to: destination.text.trim(),
          maxLegs: 2,
        ),
      ),
    );
  }

  Widget _kv(String label, String? value) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 3),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(
                width: 150,
                child: Text(label,
                    style: const TextStyle(fontWeight: FontWeight.w600))),
            Expanded(child: Text(value ?? 'Not recorded')),
          ],
        ),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Stop details')),
      body: FutureBuilder<StopDetail>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView(message: 'Loading stop…');
          }
          if (snapshot.hasError) {
            final e = snapshot.error;
            return ErrorView(
              message: e is ApiException
                  ? e.userMessage
                  : 'Could not load this stop.',
              onRetry: () => setState(() => _future = _load()),
            );
          }
          final stop = snapshot.data!;
          return ListView(
            padding: const EdgeInsets.all(AppTheme.space4),
            children: [
              Text(stop.displayName,
                  style: Theme.of(context).textTheme.headlineSmall),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 4,
                children: [
                  CoordinateStatusChip(status: stop.coordinateStatus),
                  if (stop.stopType != null) Chip(label: Text(stop.stopType!)),
                  if (stop.stopCode != null)
                    Chip(label: Text('Code: ${stop.stopCode}')),
                ],
              ),
              const SizedBox(height: AppTheme.space4),
              Card(
                margin: EdgeInsets.zero,
                child: Padding(
                  padding: const EdgeInsets.all(AppTheme.space4),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _kv('Official name', stop.officialName),
                      _kv('English name', stop.nameEn),
                      _kv('Marathi name', stop.nameMr),
                      _kv('District', stop.district),
                      _kv('Taluka', stop.taluka),
                      _kv('City / town', stop.cityOrTown),
                      _kv('State', stop.state),
                      _kv('Verification', stop.verificationStatus),
                      if (stop.aliases.isNotEmpty)
                        _kv('Also known as', stop.aliases.join(', ')),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: AppTheme.space3),
              Card(
                margin: EdgeInsets.zero,
                child: Padding(
                  padding: const EdgeInsets.all(AppTheme.space4),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Location provenance',
                          style: Theme.of(context).textTheme.titleMedium),
                      const SizedBox(height: 6),
                      if (stop.hasCoordinates &&
                          stop.latitude != null &&
                          stop.longitude != null)
                        Text(
                            'Coordinates: ${stop.latitude!.toStringAsFixed(5)}, '
                            '${stop.longitude!.toStringAsFixed(5)}')
                      else
                        const Text(
                            'No usable coordinate is recorded for this stop.'),
                      _kv('Coordinate status', stop.coordinateStatus),
                      _kv('How obtained', stop.coordinateVerificationStatus),
                      _kv('Source', stop.coordinateSource),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: AppTheme.space3),
              const Card(
                margin: EdgeInsets.zero,
                child: ListTile(
                  leading: Icon(Icons.info_outline),
                  title: Text('Routes serving this stop'),
                  subtitle: Text(
                    'The API does not expose a routes-by-stop endpoint yet, so '
                    'serving routes are not listed here. Use the journey planner '
                    'to find buses from this stop.',
                  ),
                ),
              ),
              const SizedBox(height: AppTheme.space3),
              FilledButton.icon(
                icon: const Icon(Icons.route_outlined),
                label: const Text('Plan a journey from this stop'),
                onPressed: () => _planFromHere(stop),
              ),
              if (stop.notes != null) ...[
                const SizedBox(height: AppTheme.space3),
                Text(stop.notes!, style: Theme.of(context).textTheme.bodySmall),
              ],
            ],
          );
        },
      ),
    );
  }
}
