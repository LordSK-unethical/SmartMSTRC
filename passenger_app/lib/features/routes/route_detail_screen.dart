import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../auth/auth_controller.dart';
import '../auth/login_screen.dart';

/// Route detail: ordered stops, geometry provenance, observed services and
/// observed fares (with honest ticket issuance from an observed fare).
class RouteDetailScreen extends StatefulWidget {
  const RouteDetailScreen({super.key, required this.routeId});

  final String routeId;

  @override
  State<RouteDetailScreen> createState() => _RouteDetailScreenState();
}

class _RouteDetailScreenState extends State<RouteDetailScreen> {
  late Future<_Detail> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<_Detail> _load() async {
    final api = context.read<ApiClient>();
    final id = widget.routeId;
    final results = await Future.wait<dynamic>([
      api.get('/routes/$id'),
      api.get('/routes/$id/stops'),
      api.get('/routes/$id/geometry'),
      api.get('/routes/$id/services?limit=50'.split('?').first,
          query: {'limit': '50'}),
      api.get('/fares', query: {'route_id': id, 'limit': '50'}),
    ]);
    final stopsData = asMap(results[1]);
    return _Detail(
      route: RouteSummary.fromJson(asMap(results[0])),
      stops: [
        for (final s in asList(stopsData['stops'] ?? results[1]))
          RouteStopItem.fromJson(asMap(s)),
      ],
      geometry: RouteGeometry.fromJson(asMap(results[2])),
      services: [
        for (final s in asList(results[3])) ServiceSummary.fromJson(asMap(s))
      ],
      fares: [
        for (final f in asList(results[4])) FareSummary.fromJson(asMap(f))
      ],
    );
  }

  Future<void> _issueTicket(FareSummary fare) async {
    final auth = context.read<AuthController>();
    if (!auth.isAuthenticated) {
      await Navigator.of(context).push(
        MaterialPageRoute(builder: (_) => const LoginScreen()),
      );
      if (!mounted || !context.read<AuthController>().isAuthenticated) return;
    }
    final api = context.read<ApiClient>();
    try {
      final data = asMap(await api.post(
        '/tickets',
        body: {'fare_id': fare.fareId, 'adult_count': 1},
        authenticated: true,
      ));
      if (!mounted) return;
      showDialog<void>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Ticket record issued'),
          content: Text(
            'Ticket ${data['ticket_id']} • ₹${data['total_fare']}\n\n'
            'Payment is not integrated: no payment was taken. '
            'This record only reserves the fare basis for your journey.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('OK'),
            ),
          ],
        ),
      );
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.userMessage)),
      );
    }
  }

  void _showService(ServiceSummary service) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(service.serviceName ?? service.serviceId),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _kv('Service no.', service.serviceNo),
              _kv('Type', service.busType ?? service.serviceCategory),
              _kv('Departure', service.departureTime),
              _kv('Arrival', service.arrivalTime),
              _kv('Duration (observed)', service.duration),
              _kv(
                'Operating days',
                service.operatingDaysKnown
                    ? service.operatingDays
                    : 'Not recorded (single-date observation)',
              ),
              _kv('Observed fare',
                  service.fare == null ? null : '₹${service.fare}'),
              _kv('Observation date', service.observationDate),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  Widget _kv(String label, String? value) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 3),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(
                width: 130,
                child: Text(label,
                    style: const TextStyle(fontWeight: FontWeight.w600))),
            Expanded(child: Text(value ?? 'Not recorded')),
          ],
        ),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Route details')),
      body: FutureBuilder<_Detail>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView(message: 'Loading route…');
          }
          if (snapshot.hasError) {
            final e = snapshot.error;
            return ErrorView(
              message: e is ApiException
                  ? e.userMessage
                  : 'Could not load this route.',
              onRetry: () => setState(() => _future = _load()),
            );
          }
          final detail = snapshot.data!;
          final route = detail.route;
          return ListView(
            padding: const EdgeInsets.symmetric(vertical: AppTheme.space3),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(AppTheme.space4),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(route.title,
                          style: Theme.of(context).textTheme.titleLarge),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        runSpacing: 4,
                        children: [
                          if (route.routeType != null)
                            Chip(label: Text(route.routeType!)),
                          if (route.stopCount != null)
                            Chip(label: Text('${route.stopCount} stops')),
                          if (route.routeDistanceKm != null)
                            Chip(
                                label: Text(
                                    '${route.routeDistanceKm!.toStringAsFixed(1)} km')),
                          if (route.estimatedDuration != null)
                            Chip(label: Text('~${route.estimatedDuration}')),
                          if (route.completenessStatus != null)
                            Chip(
                                label: Text(
                                    'Sequence: ${route.completenessStatus}')),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Origin: ${route.originName ?? 'Not recorded'} • '
                        'Destination: ${route.destinationName ?? 'Not recorded'}',
                      ),
                    ],
                  ),
                ),
              ),
              _sectionTitle(context, 'Ordered stops (${detail.stops.length})'),
              if (detail.stops.isEmpty)
                const Card(
                    child: ListTile(
                        title:
                            Text('No stop sequence recorded for this route.')))
              else
                for (final stop in detail.stops)
                  Card(
                    child: ListTile(
                      leading: CircleAvatar(
                        radius: 16,
                        child: Text('${stop.stopSequence}',
                            style: const TextStyle(fontSize: 12)),
                      ),
                      title: Text(stop.stopName ?? stop.stopId),
                      subtitle: Text([
                        if (stop.district != null) stop.district!,
                        if (stop.distanceFromOriginKm != null)
                          '${stop.distanceFromOriginKm!.toStringAsFixed(1)} km',
                        if (stop.isOrigin) 'Origin',
                        if (stop.isDestination) 'Destination',
                      ].join(' • ')),
                      trailing: stop.coordinateStatus != null
                          ? CoordinateStatusChip(status: stop.coordinateStatus)
                          : null,
                    ),
                  ),
              _sectionTitle(context, 'Route geometry'),
              Card(
                child: ListTile(
                  leading: Icon(
                    detail.geometry.available ? Icons.map_outlined : Icons.map,
                    color: AppTheme.primary,
                  ),
                  title: Text(detail.geometry.available
                      ? 'Derived geometry available (${detail.geometry.coordinateCount} points)'
                      : 'Geometry not available for this route'),
                  subtitle: Text([
                    'Class: ${detail.geometry.geometryClass}',
                    'Official MSRTC geometry: ${detail.geometry.officialGeometry ? 'yes' : 'no'}',
                    if (detail.geometry.note != null) detail.geometry.note!,
                  ].join('\n')),
                ),
              ),
              _sectionTitle(
                  context, 'Observed services (${detail.services.length})'),
              if (detail.services.isEmpty)
                const Card(
                    child: ListTile(
                        title: Text(
                            'No services observed for this route in the dataset.')))
              else
                for (final service in detail.services)
                  Card(
                    child: ListTile(
                      leading: const Icon(Icons.schedule_outlined),
                      title: Text(
                        '${service.departureTime ?? '?'} → ${service.arrivalTime ?? '?'}'
                        '${service.busType != null ? ' • ${service.busType}' : ''}',
                      ),
                      subtitle: Text(service.operatingDaysKnown
                          ? 'Runs: ${service.operatingDays}'
                          : 'Operating days not recorded (observation ${service.observationDate ?? 'date unknown'})'),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => _showService(service),
                    ),
                  ),
              _sectionTitle(context, 'Observed fares (${detail.fares.length})'),
              if (detail.fares.isEmpty)
                const Card(
                    child: ListTile(
                        title: Text(
                            'No observed fares for this route. Fares are never estimated.')))
              else
                for (final fare in detail.fares)
                  Card(
                    child: ListTile(
                      leading: const Icon(Icons.monetization_on_outlined),
                      title: Text(
                        '${fare.originName ?? fare.originStopId ?? '?'} → ${fare.destinationName ?? fare.destinationStopId ?? '?'}',
                      ),
                      subtitle: Text(fare.adultFare == null
                          ? 'Fare not recorded'
                          : '₹${fare.adultFare} ${fare.currency ?? ''} • observed ${fare.observationDate ?? 'date unknown'}'),
                      trailing: fare.adultFare == null
                          ? null
                          : FilledButton(
                              onPressed: () => _issueTicket(fare),
                              child: const Text('Ticket'),
                            ),
                    ),
                  ),
            ],
          );
        },
      ),
    );
  }

  Widget _sectionTitle(BuildContext context, String title) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 18, 16, 6),
        child: Text(title, style: Theme.of(context).textTheme.titleMedium),
      );
}

class _Detail {
  const _Detail({
    required this.route,
    required this.stops,
    required this.geometry,
    required this.services,
    required this.fares,
  });

  final RouteSummary route;
  final List<RouteStopItem> stops;
  final RouteGeometry geometry;
  final List<ServiceSummary> services;
  final List<FareSummary> fares;
}
