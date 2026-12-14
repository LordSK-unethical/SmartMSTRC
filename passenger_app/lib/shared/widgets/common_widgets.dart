import 'package:flutter/material.dart';

/// Shared loading / error / empty states and small atoms used across features.

class LoadingView extends StatelessWidget {
  const LoadingView({super.key, this.message = 'Loading…'});
  final String message;

  @override
  Widget build(BuildContext context) => Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const CircularProgressIndicator(),
            const SizedBox(height: 16),
            Text(message, style: Theme.of(context).textTheme.bodyMedium),
          ],
        ),
      );
}

class ErrorView extends StatelessWidget {
  const ErrorView({super.key, required this.message, this.onRetry});
  final String message;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.cloud_off_outlined,
                  size: 48, color: Theme.of(context).colorScheme.error),
              const SizedBox(height: 12),
              Text(
                message,
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodyLarge,
              ),
              if (onRetry != null) ...[
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: onRetry,
                  icon: const Icon(Icons.refresh),
                  label: const Text('Retry'),
                ),
              ],
            ],
          ),
        ),
      );
}

class EmptyView extends StatelessWidget {
  const EmptyView(
      {super.key, required this.title, required this.message, this.icon});
  final String title;
  final String message;
  final IconData? icon;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon ?? Icons.inbox_outlined, size: 48, color: Colors.grey),
              const SizedBox(height: 12),
              Text(title,
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 6),
              Text(message,
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.bodyMedium),
            ],
          ),
        ),
      );
}

/// Honest "data not recorded" marker — never a placeholder that looks real.
class UnknownValue extends StatelessWidget {
  const UnknownValue({super.key, this.label = 'Not recorded'});

  final String label;

  @override
  Widget build(BuildContext context) => Text(
        label,
        style: TextStyle(
          color: Theme.of(context).colorScheme.outline,
          fontStyle: FontStyle.italic,
        ),
      );
}

class DataSourceChip extends StatelessWidget {
  const DataSourceChip({super.key, required this.source});

  final String? source;

  @override
  Widget build(BuildContext context) {
    final label = switch (source) {
      'database' => 'Dataset',
      'mock' => 'Mock data (dev)',
      _ => 'Source: ${source ?? 'unknown'}',
    };
    return Chip(
      avatar: const Icon(Icons.storage_outlined, size: 16),
      label: Text(label),
      visualDensity: VisualDensity.compact,
    );
  }
}

class CoordinateStatusChip extends StatelessWidget {
  const CoordinateStatusChip({super.key, required this.status});

  final String? status;

  @override
  Widget build(BuildContext context) {
    final (icon, label) = switch (status) {
      'verified' => (Icons.verified_outlined, 'Location verified (OSM)'),
      'provisional' => (Icons.help_outline, 'Location provisional'),
      'quarantined' => (Icons.block, 'Location quarantined'),
      _ => (Icons.location_off_outlined, 'Location not recorded'),
    };
    return Chip(
      avatar: Icon(icon, size: 16),
      label: Text(label),
      visualDensity: VisualDensity.compact,
    );
  }
}
