import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../prototype/data/demo_data.dart';
import '../../shared/widgets/common_widgets.dart';
import '../../shared/widgets/motion.dart';
import '../../core/design_system/app_motion.dart';

class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({super.key, this.embedded = false});
  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    const items = DemoData.notifications;
    final body = Column(children: [
      const Padding(
        padding: EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, 0),
        child: StatusBanner(message: 'Sample notifications for UI review. Real service alerts are not connected.', icon: Icons.info_outline),
      ),
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md, vertical: AppSpacing.xs),
        child: Row(children: [
          Text('${items.where((n) => !state.isNotificationRead(n.id, n.unread)).length} unread', style: Theme.of(context).textTheme.bodySmall),
          const Spacer(),
          TextButton(onPressed: () => context.read<AppState>().markAllNotificationsRead(items.map((e) => e.id)), child: const Text('Mark all read')),
        ]),
      ),
      Expanded(
        child: AnimatedSwitcher(
          duration: AppMotion.duration(context, AppMotion.normal),
          switchInCurve: AppMotion.enter,
          switchOutCurve: AppMotion.exit,
          child: items.isEmpty
              ? const EmptyView(key: ValueKey('empty'), icon: Icons.notifications_none, title: 'No alerts', message: 'Service announcements and updates will appear here when available.')
              : ListView.separated(
                  key: const ValueKey('alerts'),
                  padding: const EdgeInsets.fromLTRB(AppSpacing.md, 0, AppSpacing.md, AppSpacing.md),
                  itemCount: items.length,
                  separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.xs),
                  itemBuilder: (context, i) {
                    final n = items[i];
                    final unread = !state.isNotificationRead(n.id, n.unread);
                    return StaggeredReveal(
                      index: i,
                      child: Card(
                        color: unread ? Theme.of(context).colorScheme.primary.withOpacity(0.04) : null,
                        child: ListTile(
                          leading: CircleAvatar(
                            backgroundColor: Theme.of(context).colorScheme.primary.withOpacity(0.10),
                            child: Icon(n.kind == 'update' ? Icons.tips_and_updates_outlined : Icons.campaign_outlined, color: Theme.of(context).colorScheme.primary),
                          ),
                          title: Row(children: [Expanded(child: Text(n.title, style: TextStyle(fontWeight: unread ? FontWeight.w700 : FontWeight.w500))), if (unread) Container(width: 8, height: 8, decoration: BoxDecoration(color: Theme.of(context).colorScheme.primary, shape: BoxShape.circle))]),
                          subtitle: Text('${n.message}\n${n.timeLabel}', maxLines: 3, overflow: TextOverflow.ellipsis),
                          isThreeLine: true,
                          onTap: () {
                            context.read<AppState>().markNotificationRead(n.id);
                            Navigator.of(context).push(MaterialPageRoute(builder: (_) => NotificationDetailScreen(notification: n)));
                          },
                        ),
                      ),
                    );
                  },
                ),
        ),
      ),
    ]);
    if (embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('Alerts')), body: AppPage(child: body));
  }
}

class NotificationDetailScreen extends StatelessWidget {
  const NotificationDetailScreen({super.key, required this.notification});
  final DemoNotification notification;
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Notification')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        const DemoBadge(label: 'SAMPLE'),
        const SizedBox(height: AppSpacing.sm),
        Text(notification.title, style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: AppSpacing.xs),
        Text(notification.timeLabel, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
        const SizedBox(height: AppSpacing.md),
        Card(child: Padding(padding: const EdgeInsets.all(AppSpacing.page), child: Text(notification.message, style: Theme.of(context).textTheme.bodyLarge))),
      ])),
    );
  }
}
