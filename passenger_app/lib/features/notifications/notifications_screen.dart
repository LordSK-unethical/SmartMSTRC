import 'package:flutter/material.dart';

import '../../shared/widgets/common_widgets.dart';

/// Notifications foundation screen.
///
/// No push-notification infrastructure or delay-alert source is connected,
/// so this screen honestly shows an empty state instead of fabricated
/// alerts. When a real notification source exists it will feed this list.
class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Notifications')),
      body: const EmptyView(
        icon: Icons.notifications_off_outlined,
        title: 'No notifications',
        message:
            'Push notifications are not connected yet. Service announcements '
            'and delay alerts will appear here once a real source is integrated.',
      ),
    );
  }
}
