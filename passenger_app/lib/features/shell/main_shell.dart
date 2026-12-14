import 'package:flutter/material.dart';

import '../home/home_screen.dart';
import '../notifications/notifications_screen.dart';
import '../profile/profile_screen.dart';
import '../routes/routes_screen.dart';
import '../tickets/tickets_screen.dart';

/// Primary navigation: Home, Explore, My Tickets, Notifications, Profile.
///
/// The shell owns the chrome (AppBar + NavigationBar); tab screens are
/// embedded without their own AppBars. Content is width-capped and centered
/// so layouts stay readable on tablets and web/desktop widths.
class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  int _index = 0;

  static const _titles = [
    'Smart MSRTC',
    'Explore routes',
    'My Tickets',
    'Notifications',
    'Profile',
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(_titles[_index])),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: IndexedStack(
            index: _index,
            children: const [
              HomeScreen(),
              RoutesScreen(embedded: true),
              TicketsScreen(embedded: true),
              NotificationsScreen(embedded: true),
              ProfileScreen(embedded: true),
            ],
          ),
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (value) => setState(() => _index = value),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Home'),
          NavigationDestination(
              icon: Icon(Icons.explore_outlined), label: 'Explore'),
          NavigationDestination(
              icon: Icon(Icons.confirmation_number_outlined),
              label: 'My Tickets'),
          NavigationDestination(
              icon: Icon(Icons.notifications_outlined), label: 'Notifications'),
          NavigationDestination(
              icon: Icon(Icons.person_outline), label: 'Profile'),
        ],
      ),
    );
  }
}
