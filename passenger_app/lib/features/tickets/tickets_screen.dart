import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../auth/auth_controller.dart';
import '../auth/login_screen.dart';

/// Passenger's ticket records (GET /tickets/mine).
/// Tickets are records priced from observed fares; payment is not integrated
/// and the UI says so wherever a ticket is shown.
class TicketsScreen extends StatefulWidget {
  const TicketsScreen({super.key});

  @override
  State<TicketsScreen> createState() => _TicketsScreenState();
}

class _TicketsScreenState extends State<TicketsScreen> {
  Future<List<Ticket>>? _future;

  @override
  void initState() {
    super.initState();
    if (context.read<AuthController>().isAuthenticated) {
      _future = _load();
    }
  }

  Future<List<Ticket>> _load() async {
    final api = context.read<ApiClient>();
    final data = await api.get('/tickets/mine',
        query: {'limit': '50'}, authenticated: true);
    return [for (final t in asList(data)) Ticket.fromJson(asMap(t))];
  }

  Future<void> _cancel(Ticket ticket) async {
    final api = context.read<ApiClient>();
    try {
      await api.patch('/tickets/${ticket.ticketId}/cancel',
          body: const {}, authenticated: true);
      if (!mounted) return;
      setState(() => _future = _load());
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(e.userMessage)));
    }
  }

  void _showDetail(Ticket ticket) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('Ticket ${ticket.ticketId}'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Route: ${ticket.routeId}'),
            Text('Status: ${ticket.status}'),
            Text('Passengers: ${ticket.adultCount}'),
            Text(
                'Fare basis: ${ticket.totalFare == null ? 'Not recorded' : '₹${ticket.totalFare} ${ticket.currency ?? ''}'}'),
            const SizedBox(height: 8),
            Chip(
              avatar: const Icon(Icons.info_outline, size: 16),
              label:
                  Text('Payment: ${ticket.paymentStatus} (no payment taken)'),
            ),
            if (ticket.issuedAt != null) Text('Issued: ${ticket.issuedAt}'),
          ],
        ),
        actions: [
          if (ticket.status == 'issued')
            TextButton(
              onPressed: () async {
                Navigator.of(context).pop();
                await _cancel(ticket);
              },
              child: const Text('Cancel ticket'),
            ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final signedIn = context.watch<AuthController>().isAuthenticated;
    return Scaffold(
      appBar: AppBar(title: const Text('My tickets')),
      body: !signedIn
          ? Center(
              child: Padding(
                padding: const EdgeInsets.all(AppTheme.space4),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text('Sign in to view your ticket records.',
                        textAlign: TextAlign.center),
                    const SizedBox(height: 12),
                    FilledButton(
                      onPressed: () async {
                        final auth = context.read<AuthController>();
                        await Navigator.of(context).push(
                          MaterialPageRoute(
                              builder: (_) => const LoginScreen()),
                        );
                        if (auth.isAuthenticated) {
                          setState(() => _future = _load());
                        }
                      },
                      child: const Text('Sign in'),
                    ),
                  ],
                ),
              ),
            )
          : FutureBuilder<List<Ticket>>(
              future: _future ??= _load(),
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const LoadingView(message: 'Loading tickets…');
                }
                if (snapshot.hasError) {
                  final e = snapshot.error;
                  return ErrorView(
                    message: e is ApiException
                        ? e.userMessage
                        : 'Could not load tickets.',
                    onRetry: () => setState(() => _future = _load()),
                  );
                }
                final tickets = snapshot.data ?? const [];
                if (tickets.isEmpty) {
                  return const EmptyView(
                    icon: Icons.confirmation_number_outlined,
                    title: 'No tickets yet',
                    message:
                        'Issue a ticket from an observed fare on a route page.',
                  );
                }
                return ListView(
                  padding:
                      const EdgeInsets.symmetric(vertical: AppTheme.space3),
                  children: [
                    for (final ticket in tickets)
                      Card(
                        child: ListTile(
                          leading: const Icon(
                              Icons.confirmation_number_outlined,
                              color: AppTheme.primary),
                          title: Text(ticket.routeId),
                          subtitle: Text(
                            '${ticket.status} • ${ticket.adultCount} adult(s) • '
                            '${ticket.totalFare == null ? 'Fare not recorded' : '₹${ticket.totalFare}'} • '
                            'payment: ${ticket.paymentStatus}',
                          ),
                          trailing: const Icon(Icons.chevron_right),
                          onTap: () => _showDetail(ticket),
                        ),
                      ),
                  ],
                );
              },
            ),
    );
  }
}
