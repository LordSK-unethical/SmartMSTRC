import 'package:flutter/material.dart';

import '../../app/theme/app_theme.dart';
import '../routes/routes_screen.dart';

/// Live tracking placeholder with an honest unavailable state.
///
/// No vehicle GPS feed or real-time provider is connected to the backend, so
/// this screen must never draw a moving bus, a fabricated position, or label
/// static route geometry as "live". The integration boundary (a backend
/// vehicle-position feed) is documented in docs/REMAINING_LIMITATIONS.md.
class LiveTrackingScreen extends StatelessWidget {
  const LiveTrackingScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Live tracking')),
      body: ListView(
        padding: const EdgeInsets.all(AppTheme.space4),
        children: [
          const Icon(Icons.my_location_outlined, size: 64, color: Colors.grey),
          const SizedBox(height: 16),
          Text(
            'Live bus tracking is unavailable',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 8),
          const Text(
            'No live vehicle GPS feed is connected yet, so bus positions '
            'cannot be shown. Route geometry in this app is derived/static '
            'dataset geometry and is never presented as live tracking.',
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 24),
          FilledButton.icon(
            icon: const Icon(Icons.route_outlined),
            label: const Text('Browse routes meanwhile'),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const RoutesScreen()),
            ),
          ),
        ],
      ),
    );
  }
}
