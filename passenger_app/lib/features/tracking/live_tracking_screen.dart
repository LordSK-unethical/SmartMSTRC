import 'package:flutter/material.dart';

import '../../core/design_system/app_tokens.dart';
import '../../shared/widgets/common_widgets.dart';
import '../routes/routes_screen.dart';

class LiveTrackingScreen extends StatelessWidget {
  const LiveTrackingScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Live tracking')),
      body: AppPage(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.page),
          children: [
            Card(
              child: Container(
                height: 220,
                decoration: BoxDecoration(
                  color: scheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(AppRadii.card),
                ),
                child: Center(
                  child: Column(mainAxisSize: MainAxisSize.min, children: [
                    Icon(Icons.map_outlined, size: 56, color: scheme.outline),
                    const SizedBox(height: AppSpacing.sm),
                    Text('Map view (no live feed connected)',
                        style: TextStyle(color: scheme.onSurfaceVariant, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 4),
                    Text('Real-time vehicle positions are unavailable', style: TextStyle(color: scheme.onSurfaceVariant, fontSize: 12)),
                  ]),
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            const StatusBanner(
              icon: Icons.info_outline,
              message: 'Live bus tracking is not connected in this prototype. No GPS coordinates are fabricated or shown as real vehicle movement.',
            ),
            const SizedBox(height: AppSpacing.md),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.page),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('How tracking will work', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: AppSpacing.sm),
                  _step(context, '1', 'Select a route or journey'),
                  _step(context, '2', 'A live vehicle feed provides position updates (future)'),
                  _step(context, '3', 'You see bus location and stop progress in real time'),
                ]),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            FilledButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RoutesScreen())), icon: const Icon(Icons.alt_route), label: const Text('Browse routes')),
            const SizedBox(height: AppSpacing.sm),
            OutlinedButton.icon(onPressed: () => Navigator.of(context).popUntil((r) => r.isFirst), icon: const Icon(Icons.home_outlined), label: const Text('Back to home')),
            const SizedBox(height: AppSpacing.lg),
            Text('What you can do now', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            const Card(child: ListTile(leading: Icon(Icons.search), title: Text('Plan a journey'), subtitle: Text('Use journey search to find sample route options.'))),
          ],
        ),
      ),
    );
  }

  Widget _step(BuildContext context, String n, String text) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.sm),
      child: Row(children: [
        CircleAvatar(radius: 12, backgroundColor: scheme.primary.withOpacity(0.12), child: Text(n, style: TextStyle(fontSize: 11, color: scheme.primary, fontWeight: FontWeight.w700))),
        const SizedBox(width: AppSpacing.sm),
        Expanded(child: Text(text)),
      ]),
    );
  }
}
