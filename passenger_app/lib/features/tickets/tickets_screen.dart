import 'package:flutter/material.dart';

import '../../core/design_system/app_tokens.dart';
import '../../prototype/data/demo_data.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';

class TicketsScreen extends StatelessWidget {
  const TicketsScreen({super.key, this.embedded = false});
  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final body = DefaultTabController(
      length: 2,
      child: Column(
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, 0),
            child: StatusBanner(message: 'Demo ticket records for UI review only. Not valid for travel. No real booking or payment.', icon: Icons.info_outline),
          ),
          const TabBar(tabs: [Tab(text: 'Upcoming'), Tab(text: 'Past')]),
          Expanded(
            child: TabBarView(children: [
              _TicketList(tickets: DemoData.tickets.where((t) => t.status.toLowerCase().contains('upcoming')).toList(), emptyTitle: 'No upcoming tickets', emptyMsg: 'When ticketing is available, your upcoming trips will appear here.'),
              _TicketList(tickets: DemoData.tickets.where((t) => !t.status.toLowerCase().contains('upcoming')).toList(), emptyTitle: 'No past tickets', emptyMsg: 'Completed trips will appear here once ticketing is available.'),
            ]),
          ),
        ],
      ),
    );
    if (embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('My Tickets')), body: AppPage(child: body));
  }
}

class _TicketList extends StatelessWidget {
  const _TicketList({required this.tickets, required this.emptyTitle, required this.emptyMsg});
  final List<DemoTicket> tickets;
  final String emptyTitle;
  final String emptyMsg;
  @override
  Widget build(BuildContext context) {
    if (tickets.isEmpty) {
      return Reveal(child: EmptyView(icon: Icons.confirmation_number_outlined, title: emptyTitle, message: emptyMsg));
    }
    return ListView.separated(
      padding: const EdgeInsets.all(AppSpacing.page),
      itemCount: tickets.length,
      separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.sm),
      itemBuilder: (context, i) => StaggeredReveal(index: i, child: _TicketCard(ticket: tickets[i])),
    );
  }
}

class _TicketCard extends StatelessWidget {
  const _TicketCard({required this.ticket});
  final DemoTicket ticket;
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final upcoming = ticket.status.toLowerCase().contains('upcoming');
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
              Expanded(child: Text(ticket.id, style: Theme.of(context).textTheme.titleSmall)),
              const DemoBadge(),
            ]),
            const SizedBox(height: AppSpacing.sm),
            Text(ticket.route, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 4),
            Text('${ticket.dateLabel} • ${ticket.seats}', style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
            const SizedBox(height: AppSpacing.sm),
            Row(children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(color: (upcoming ? scheme.secondary : scheme.outline).withOpacity(0.12), borderRadius: BorderRadius.circular(AppRadii.pill)),
                child: Text(ticket.status, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: upcoming ? scheme.secondary : scheme.onSurfaceVariant)),
              ),
              const Spacer(),
              Text('View details', style: TextStyle(color: scheme.primary, fontWeight: FontWeight.w600)),
              Icon(Icons.chevron_right, color: scheme.primary, size: 18),
            ]),
          ]),
        ),
      ),
    );
  }
}

class TicketDetailScreen extends StatelessWidget {
  const TicketDetailScreen({super.key, required this.ticket});
  final DemoTicket ticket;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Ticket details')),
      body: AppPage(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.page),
          children: [
            const StatusBanner(message: 'Demonstration ticket only. Not valid for boarding or payment.', icon: Icons.warning_amber_rounded),
            const SizedBox(height: AppSpacing.md),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.page),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [Expanded(child: Text(ticket.route, style: Theme.of(context).textTheme.titleLarge)), const DemoBadge(label: 'DEMO TICKET')]),
                  const SizedBox(height: AppSpacing.md),
                  _row(context, 'Ticket ID', ticket.id),
                  _row(context, 'Passenger', ticket.passenger),
                  _row(context, 'Date', ticket.dateLabel),
                  _row(context, 'Seats', ticket.seats),
                  _row(context, 'Status', ticket.status),
                  _row(context, 'Fare', 'Not available'),
                  const Divider(),
                  _row(context, 'Payment', 'Not connected'),
                ]),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.lg),
                child: Column(children: [
                  Container(
                    width: 160,
                    height: 160,
                    decoration: BoxDecoration(
                      color: scheme.surfaceContainerHighest,
                      borderRadius: BorderRadius.circular(AppRadii.md),
                      border: Border.all(color: scheme.outline),
                    ),
                    child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
                      Icon(Icons.qr_code_2, size: 72, color: scheme.outline),
                      const SizedBox(height: 8),
                      Text('Demo QR placeholder', style: TextStyle(color: scheme.onSurfaceVariant, fontSize: 12)),
                    ]),
                  ),
                  const SizedBox(height: AppSpacing.sm),
                  const Text('Not a valid ticket QR. For visual layout only.', textAlign: TextAlign.center, style: TextStyle(fontSize: 12)),
                ]),
              ),
            ),
            const SizedBox(height: AppSpacing.md),
            Text(ticket.note, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
          ],
        ),
      ),
    );
  }

  Widget _row(BuildContext context, String l, String v) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(children: [
        SizedBox(width: 110, child: Text(l, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant))),
        Expanded(child: Text(v, style: const TextStyle(fontWeight: FontWeight.w500))),
      ]),
    );
  }
}
