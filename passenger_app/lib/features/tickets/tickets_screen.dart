import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_repository.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../auth/login_screen.dart';

/// Ticket records from the backend. Guests are asked to sign in; no sample
/// tickets are shown, because a sample ticket could be mistaken for a real one.
class TicketsScreen extends StatelessWidget {
  const TicketsScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final body = state.signedIn
        ? _SignedInTickets(key: ValueKey('signed-in-tickets-${state.ticketsVersion}'))
        : const _GuestTickets(key: ValueKey('guest-tickets'));
    if (embedded) return body;
    return Scaffold(
      appBar: AppBar(title: const Text('My Tickets')),
      body: AppPage(child: body),
    );
  }
}

class _GuestTickets extends StatelessWidget {
  const _GuestTickets({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, 0),
          child: Column(children: [
            const StatusBanner(
              message: 'Sign in to see the ticket records on your account. Ticket records are not payments and are not a seat reservation.',
              icon: Icons.info_outline,
            ),
            const SizedBox(height: AppSpacing.sm),
            FilledButton.icon(
              onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LoginScreen())),
              icon: const Icon(Icons.login),
              label: const Text('Sign in'),
            ),
          ]),
        ),
        const TabBar(tabs: [Tab(text: 'Upcoming'), Tab(text: 'Past')]),
        const Expanded(
          child: TabBarView(children: [
            EmptyView(icon: Icons.confirmation_number_outlined, title: 'Sign in to view tickets', message: 'Upcoming ticket records appear here after you sign in.'),
            EmptyView(icon: Icons.confirmation_number_outlined, title: 'Sign in to view tickets', message: 'Past ticket records appear here after you sign in.'),
          ]),
        ),
      ]),
    );
  }
}

class _SignedInTickets extends StatefulWidget {
  const _SignedInTickets({super.key});

  @override
  State<_SignedInTickets> createState() => _SignedInTicketsState();
}

class _SignedInTicketsState extends State<_SignedInTickets> {
  bool _loading = true;
  String? _error;
  List<TicketRecord> _tickets = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final tickets = await context.read<ApiRepository>().listMyTickets();
      if (!mounted) return;
      setState(() {
        _tickets = tickets;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e is ApiException ? e.userMessage : 'Could not load tickets.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final upcoming = _tickets.where((t) => t.isIssued).toList();
    final past = _tickets.where((t) => !t.isIssued).toList();
    return DefaultTabController(
      length: 2,
      child: Column(children: [
        const Padding(
          padding: EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, 0),
          child: StatusBanner(
            message: 'Ticket records from your account. Payment is not integrated, so no ticket shows a payment.',
            icon: Icons.info_outline,
          ),
        ),
        const TabBar(tabs: [Tab(text: 'Upcoming'), Tab(text: 'Past')]),
        Expanded(
          child: _loading
              ? const SkeletonList()
              : _error != null
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(AppSpacing.xl),
                        child: Column(mainAxisSize: MainAxisSize.min, children: [
                          Icon(Icons.cloud_off_outlined, size: 48, color: Theme.of(context).colorScheme.outline),
                          const SizedBox(height: AppSpacing.md),
                          Text(_error!, textAlign: TextAlign.center),
                          const SizedBox(height: AppSpacing.md),
                          FilledButton(onPressed: _load, child: const Text('Retry')),
                        ]),
                      ),
                    )
                  : TabBarView(children: [
                      _TicketList(
                        tickets: upcoming,
                        onRefresh: _load,
                        emptyTitle: 'No upcoming tickets',
                        emptyMessage: 'Ticket records you create from a journey fare appear here.',
                      ),
                      _TicketList(
                        tickets: past,
                        onRefresh: _load,
                        emptyTitle: 'No past tickets',
                        emptyMessage: 'Cancelled or used ticket records appear here.',
                      ),
                    ]),
        ),
      ]),
    );
  }
}

class _TicketList extends StatelessWidget {
  const _TicketList({
    required this.tickets,
    required this.onRefresh,
    required this.emptyTitle,
    required this.emptyMessage,
  });

  final List<TicketRecord> tickets;
  final Future<void> Function() onRefresh;
  final String emptyTitle;
  final String emptyMessage;

  @override
  Widget build(BuildContext context) {
    if (tickets.isEmpty) {
      return RefreshIndicator(
        onRefresh: onRefresh,
        child: ListView(children: [
          Reveal(child: EmptyView(icon: Icons.confirmation_number_outlined, title: emptyTitle, message: emptyMessage)),
        ]),
      );
    }
    return RefreshIndicator(
      onRefresh: onRefresh,
      child: ListView.separated(
        padding: const EdgeInsets.all(AppSpacing.page),
        itemCount: tickets.length,
        separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.sm),
        itemBuilder: (context, i) => StaggeredReveal(index: i, child: _TicketCard(ticket: tickets[i])),
      ),
    );
  }
}

class _TicketCard extends StatelessWidget {
  const _TicketCard({required this.ticket});

  final TicketRecord ticket;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final issued = ticket.issuedAt != null && ticket.issuedAt!.length >= 10
        ? ticket.issuedAt!.substring(0, 10)
        : 'Issue date not recorded';
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(AppRadii.card),
        onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => TicketDetailScreen(ticket: ticket))),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.page),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Icon(Icons.confirmation_number_outlined, color: scheme.primary),
              const SizedBox(width: AppSpacing.xs),
              Expanded(child: Text(ticket.ticketId, style: Theme.of(context).textTheme.titleSmall)),
            ]),
            const SizedBox(height: AppSpacing.sm),
            Text('Route ${ticket.routeId}', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 4),
            Text('$issued • ${ticket.adultCount} adult${ticket.adultCount == 1 ? '' : 's'}',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
            const SizedBox(height: AppSpacing.sm),
            Row(children: [
              Text(ticket.status, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: scheme.onSurfaceVariant)),
              const Spacer(),
              Text(ticket.fareLabel, style: Theme.of(context).textTheme.bodySmall),
              const SizedBox(width: AppSpacing.xs),
              Icon(Icons.chevron_right, color: scheme.primary, size: 18),
            ]),
          ]),
        ),
      ),
    );
  }
}

class TicketDetailScreen extends StatefulWidget {
  const TicketDetailScreen({super.key, required this.ticket});

  final TicketRecord ticket;

  @override
  State<TicketDetailScreen> createState() => _TicketDetailScreenState();
}

class _TicketDetailScreenState extends State<TicketDetailScreen> {
  late TicketRecord _ticket = widget.ticket;
  bool _busy = false;
  String? _error;

  Future<void> _cancel() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Cancel this ticket record?'),
        content: const Text('The record is marked cancelled. No refund is implied because no payment was taken.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Keep')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Cancel record')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final updated = await context.read<ApiRepository>().cancelTicket(_ticket.ticketId);
      if (!mounted) return;
      context.read<AppState>().markTicketsChanged();
      setState(() {
        _ticket = updated;
        _busy = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e is ApiException ? e.userMessage : 'Could not cancel the ticket record.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Ticket details')),
      body: AppPage(
        child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
          const StatusBanner(
            message: 'Backend ticket record. Payment status: not integrated, so no payment was taken.',
            icon: Icons.info_outline,
          ),
          const SizedBox(height: AppSpacing.md),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.page),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(_ticket.ticketId, style: Theme.of(context).textTheme.titleLarge),
                const SizedBox(height: AppSpacing.md),
                _row(context, 'Route ID', _ticket.routeId),
                _row(context, 'Boarding stop ID', _ticket.originStopId ?? 'Not recorded'),
                _row(context, 'Alighting stop ID', _ticket.destinationStopId ?? 'Not recorded'),
                _row(context, 'Status', _ticket.status),
                _row(context, 'Adults', '${_ticket.adultCount}'),
                _row(context, 'Observed fare', _ticket.fareLabel),
                _row(context, 'Issued at', _ticket.issuedAt ?? 'Not recorded'),
                _row(context, 'Payment status', _ticket.paymentStatus),
              ]),
            ),
          ),
          if (_error != null) ...[
            const SizedBox(height: AppSpacing.md),
            StatusBanner(message: _error!, icon: Icons.error_outline, color: scheme.error),
          ],
          if (_ticket.isIssued) ...[
            const SizedBox(height: AppSpacing.md),
            OutlinedButton.icon(
              onPressed: _busy ? null : _cancel,
              icon: _busy
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.cancel_outlined),
              label: const Text('Cancel ticket record'),
            ),
          ],
        ]),
      ),
    );
  }

  Widget _row(BuildContext context, String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(children: [
        SizedBox(width: 150, child: Text(label, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant))),
        Expanded(child: Text(value, style: const TextStyle(fontWeight: FontWeight.w500))),
      ]),
    );
  }
}
