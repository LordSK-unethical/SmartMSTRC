import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../auth/auth_controller.dart';
import '../auth/login_screen.dart';

/// Passenger occupancy lookup for a trip.
///
/// Shows the latest conductor observation only when one exists, labelled
/// observed/estimated with its timestamp. When nothing is recorded the app
/// says so plainly — it never claims confirmed seat availability.
class OccupancyScreen extends StatefulWidget {
  const OccupancyScreen({super.key, this.initialTripId});

  final String? initialTripId;

  @override
  State<OccupancyScreen> createState() => _OccupancyScreenState();
}

class _OccupancyScreenState extends State<OccupancyScreen> {
  final _tripId = TextEditingController();
  OccupancyObservation? _latest;
  bool _searched = false;
  bool _loading = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    if (widget.initialTripId != null) {
      _tripId.text = widget.initialTripId!;
    }
  }

  @override
  void dispose() {
    _tripId.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final tripId = _tripId.text.trim();
    if (tripId.isEmpty) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final data = await api.get(
        '/trips/$tripId/occupancy/latest',
        authenticated: true,
      );
      setState(() {
        _latest =
            data == null ? null : OccupancyObservation.fromJson(asMap(data));
        _searched = true;
      });
    } on ApiException catch (e) {
      setState(() => _error = e.userMessage);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final signedIn = context.watch<AuthController>().isAuthenticated;
    return Scaffold(
      appBar: AppBar(title: const Text('Bus occupancy')),
      body: ListView(
        padding: const EdgeInsets.all(AppTheme.space4),
        children: [
          if (!signedIn) ...[
            const Text('Sign in to look up trip occupancy.'),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const LoginScreen()),
              ),
              child: const Text('Sign in'),
            ),
            const SizedBox(height: AppTheme.space6),
          ],
          TextField(
            controller: _tripId,
            decoration: const InputDecoration(
              labelText: 'Trip ID',
              prefixIcon: Icon(Icons.confirmation_number_outlined),
            ),
          ),
          const SizedBox(height: AppTheme.space3),
          FilledButton.icon(
            onPressed: (_loading || !signedIn) ? null : _load,
            icon: const Icon(Icons.search),
            label: const Text('Check occupancy'),
          ),
          const SizedBox(height: AppTheme.space4),
          if (_loading) const LoadingView(message: 'Loading occupancy…'),
          if (_error != null) ErrorView(message: _error!, onRetry: _load),
          if (!_loading && _searched && _latest == null && _error == null)
            const EmptyView(
              icon: Icons.people_outline,
              title: 'No occupancy recorded',
              message:
                  'The conductor has not reported a passenger count for this trip yet. '
                  'Seat availability is not shown because it is not known.',
            ),
          if (_latest != null) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppTheme.space4),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.people, color: AppTheme.primary),
                        const SizedBox(width: 8),
                        Text(
                          '${_latest!.occupancyCount} passengers',
                          style: Theme.of(context).textTheme.titleLarge,
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Chip(
                        label: Text(_latest!.kind == 'observed'
                            ? 'Observed count'
                            : 'Estimated count')),
                    const SizedBox(height: 8),
                    Text('Recorded: ${_latest!.recordedAt ?? 'unknown time'}'),
                    if (_latest!.source != null)
                      Text('Source: ${_latest!.source}'),
                    if (_latest!.boardedCount != null)
                      Text(
                          'Boarded since last report: ${_latest!.boardedCount}'),
                    const SizedBox(height: 8),
                    const Text(
                      'This is the latest reported headcount, not a confirmed '
                      'seat-availability guarantee.',
                      style: TextStyle(fontSize: 12),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
