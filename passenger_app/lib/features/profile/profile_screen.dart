import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../shared/widgets/common_widgets.dart';
import '../auth/login_screen.dart';
import '../auth/register_screen.dart';
import '../settings/settings_screen.dart';
import '../help/help_screen.dart';
import '../tickets/tickets_screen.dart';
import '../notifications/notifications_screen.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key, this.embedded = false, this.onNavigateTab});
  final bool embedded;
  final void Function(int index)? onNavigateTab;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final scheme = Theme.of(context).colorScheme;
    final signedIn = state.signedInDemo;

    final body = ListView(
      padding: const EdgeInsets.all(AppSpacing.page),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.page),
            child: Row(children: [
              CircleAvatar(radius: 28, backgroundColor: scheme.primary.withOpacity(0.12), child: Icon(signedIn ? Icons.person : Icons.person_outline, color: scheme.primary, size: 30)),
              const SizedBox(width: AppSpacing.md),
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(signedIn ? (state.profile.name.isEmpty ? 'Passenger' : state.profile.name) : 'Guest traveller', style: Theme.of(context).textTheme.titleLarge),
                const SizedBox(height: 2),
                Text(signedIn ? state.profile.email : 'Sign in to manage your account (prototype)', style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
                if (signedIn && state.profile.phone.isNotEmpty) Text(state.profile.phone, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
              ])),
              if (signedIn) const DemoBadge(label: 'DEMO'),
            ]),
          ),
        ),
        const SizedBox(height: AppSpacing.md),
        if (!signedIn) ...[
          FilledButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LoginScreen())), icon: const Icon(Icons.login), label: const Text('Sign in')),
          const SizedBox(height: AppSpacing.sm),
          OutlinedButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RegisterScreen())), icon: const Icon(Icons.person_add_outlined), label: const Text('Create account')),
          const SizedBox(height: AppSpacing.sm),
          const StatusBanner(message: 'Guest browsing is available. Login/Register are UI prototypes — no real authentication is performed.', icon: Icons.info_outline),
        ] else ...[
          OutlinedButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const EditProfileScreen())), icon: const Icon(Icons.edit_outlined), label: const Text('Edit profile')),
        ],
        const SizedBox(height: AppSpacing.lg),
        Text('Account & app', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: AppSpacing.sm),
        _tile(context, Icons.confirmation_number_outlined, 'My tickets', 'View demo ticket records', () => onNavigateTab != null ? onNavigateTab!(2) : Navigator.of(context).push(MaterialPageRoute(builder: (_) => const TicketsScreen()))),
        _tile(context, Icons.notifications_outlined, 'Notifications', 'Alerts and updates', () => onNavigateTab != null ? onNavigateTab!(3) : Navigator.of(context).push(MaterialPageRoute(builder: (_) => const NotificationsScreen()))),
        _tile(context, Icons.settings_outlined, 'Settings', 'Theme, language, accessibility', () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SettingsScreen()))),
        _tile(context, Icons.help_outline_rounded, 'Help & support', 'FAQ and feedback', () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const HelpScreen()))),
        _tile(context, Icons.info_outline, 'About Smart MSRTC', 'App information', () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const AboutScreen()))),
        if (signedIn) ...[
          const SizedBox(height: AppSpacing.md),
          TextButton.icon(
            onPressed: () async {
              final ok = await showDialog<bool>(context: context, builder: (c) => AlertDialog(
                title: const Text('Sign out?'),
                content: const Text('This will clear the local demo session on this device.'),
                actions: [TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancel')), FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Sign out'))],
              ));
              if (ok == true && context.mounted) {
                context.read<AppState>().signOutDemo();
                ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Signed out (demo session).')));
              }
            },
            icon: Icon(Icons.logout, color: scheme.error),
            label: Text('Sign out', style: TextStyle(color: scheme.error)),
          ),
        ],
      ],
    );
    if (embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('Profile')), body: AppPage(child: body));
  }

  Widget _tile(BuildContext context, IconData icon, String title, String subtitle, VoidCallback onTap) => Card(
        margin: const EdgeInsets.only(bottom: AppSpacing.xs),
        child: ListTile(leading: Icon(icon), title: Text(title), subtitle: Text(subtitle), trailing: const Icon(Icons.chevron_right), onTap: onTap),
      );
}

class EditProfileScreen extends StatefulWidget {
  const EditProfileScreen({super.key});
  @override
  State<EditProfileScreen> createState() => _EditProfileScreenState();
}

class _EditProfileScreenState extends State<EditProfileScreen> {
  final _form = GlobalKey<FormState>();
  late final TextEditingController _name;
  late final TextEditingController _email;
  late final TextEditingController _phone;

  @override
  void initState() {
    super.initState();
    final p = context.read<AppState>().profile;
    _name = TextEditingController(text: p.name);
    _email = TextEditingController(text: p.email);
    _phone = TextEditingController(text: p.phone);
  }

  @override
  void dispose() { _name.dispose(); _email.dispose(); _phone.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Edit profile')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        const StatusBanner(message: 'Local demo only. Changes are stored on this device and are not sent to any server.', icon: Icons.info_outline),
        const SizedBox(height: AppSpacing.md),
        Form(key: _form, child: Column(children: [
          TextFormField(controller: _name, decoration: const InputDecoration(labelText: 'Full name', prefixIcon: Icon(Icons.person_outline)), validator: (v) => (v == null || v.trim().length < 2) ? 'Enter your name' : null),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _email, decoration: const InputDecoration(labelText: 'Email', prefixIcon: Icon(Icons.email_outlined)), keyboardType: TextInputType.emailAddress, validator: (v) => (v != null && v.contains('@')) ? null : 'Enter a valid email'),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _phone, decoration: const InputDecoration(labelText: 'Mobile number', prefixIcon: Icon(Icons.phone_outlined)), keyboardType: TextInputType.phone, validator: (v) => (v != null && v.trim().length >= 8) ? null : 'Enter a valid mobile number'),
          const SizedBox(height: AppSpacing.lg),
          SizedBox(width: double.infinity, child: FilledButton(onPressed: () {
            if (!_form.currentState!.validate()) return;
            context.read<AppState>().updateProfile(DemoProfile(name: _name.text.trim(), email: _email.text.trim(), phone: _phone.text.trim()));
            ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Profile updated locally (demo).')));
            Navigator.of(context).pop();
          }, child: const Text('Save changes'))),
          const SizedBox(height: AppSpacing.sm),
          SizedBox(width: double.infinity, child: OutlinedButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Cancel'))),
        ])),
      ])),
    );
  }
}

class AboutScreen extends StatelessWidget {
  const AboutScreen({super.key});
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('About')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        Card(child: Padding(padding: const EdgeInsets.all(AppSpacing.lg), child: Column(children: [
          Container(width: 72, height: 72, decoration: BoxDecoration(color: Theme.of(context).colorScheme.primary, borderRadius: BorderRadius.circular(20)), child: const Icon(Icons.directions_bus_rounded, color: Colors.white, size: 40)),
          const SizedBox(height: AppSpacing.md),
          Text('Smart MSRTC', style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 4),
          Text('Passenger application (UI/UX prototype)', style: Theme.of(context).textTheme.bodyMedium),
          const SizedBox(height: 4),
          Text('Version 1.0.0 (prototype)', style: Theme.of(context).textTheme.bodySmall),
        ]))),
        const SizedBox(height: AppSpacing.md),
        const Card(child: Padding(padding: EdgeInsets.all(AppSpacing.md), child: Text('Smart MSRTC is a passenger travel companion concept for Maharashtra State Road Transport services. This build demonstrates the UI/UX and user journeys and is not an official MSRTC application. No live data, booking, or payment is connected.'))),
      ])),
    );
  }
}
