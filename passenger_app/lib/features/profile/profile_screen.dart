import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../core/errors/api_exception.dart';
import '../../shared/widgets/common_widgets.dart';
import '../auth/login_screen.dart';
import '../auth/register_screen.dart';
import '../help/help_screen.dart';
import '../notifications/notifications_screen.dart';
import '../settings/settings_screen.dart';
import '../tickets/tickets_screen.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key, this.embedded = false, this.onNavigateTab});

  final bool embedded;
  final void Function(int index)? onNavigateTab;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final scheme = Theme.of(context).colorScheme;
    final signedIn = state.signedIn;

    final body = ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
      Card(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.page),
          child: Row(children: [
            CircleAvatar(radius: 28, backgroundColor: scheme.primary.withOpacity(0.12), child: Icon(signedIn ? Icons.person : Icons.person_outline, color: scheme.primary, size: 30)),
            const SizedBox(width: AppSpacing.md),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(signedIn ? state.profile.name : 'Guest traveller', style: Theme.of(context).textTheme.titleLarge),
                const SizedBox(height: 2),
                Text(signedIn ? state.profile.email : 'Sign in to manage your account', style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
                if (signedIn && state.profile.phone.isNotEmpty)
                  Text(state.profile.phone, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: scheme.onSurfaceVariant)),
              ]),
            ),
          ]),
        ),
      ),
      const SizedBox(height: AppSpacing.md),
      if (!signedIn) ...[
        FilledButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LoginScreen())), icon: const Icon(Icons.login), label: const Text('Sign in')),
        const SizedBox(height: AppSpacing.sm),
        OutlinedButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RegisterScreen())), icon: const Icon(Icons.person_add_outlined), label: const Text('Create account')),
        const SizedBox(height: AppSpacing.sm),
        StatusBanner(message: 'Guest browsing works without an account. Signing in uses the backend (${state.envLabel}).', icon: Icons.info_outline),
      ] else ...[
        OutlinedButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const EditProfileScreen())), icon: const Icon(Icons.edit_outlined), label: const Text('Edit profile')),
        const SizedBox(height: AppSpacing.sm),
        OutlinedButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ChangePasswordScreen())), icon: const Icon(Icons.lock_outline), label: const Text('Change password')),
      ],
      const SizedBox(height: AppSpacing.lg),
      Text('Account & app', style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: AppSpacing.sm),
      _tile(context, Icons.confirmation_number_outlined, 'My tickets', signedIn ? 'Ticket records on your account' : 'Sign in to view ticket records', () => onNavigateTab != null ? onNavigateTab!(2) : Navigator.of(context).push(MaterialPageRoute(builder: (_) => const TicketsScreen()))),
      _tile(context, Icons.notifications_outlined, 'Notifications', 'Alerts and updates (sample, not connected)', () => onNavigateTab != null ? onNavigateTab!(3) : Navigator.of(context).push(MaterialPageRoute(builder: (_) => const NotificationsScreen()))),
      _tile(context, Icons.settings_outlined, 'Settings', 'Theme, language, accessibility', () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SettingsScreen()))),
      _tile(context, Icons.help_outline_rounded, 'Help & support', 'FAQ and feedback', () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const HelpScreen()))),
      _tile(context, Icons.dns_outlined, 'Backend connection', 'Environment: ${state.envLabel}', () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const BackendConnectionScreen()))),
      _tile(context, Icons.info_outline, 'About Smart MSRTC', 'App information', () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const AboutScreen()))),
      if (signedIn) ...[
        const SizedBox(height: AppSpacing.md),
        TextButton.icon(
          onPressed: () async {
            final ok = await showDialog<bool>(
              context: context,
              builder: (c) => AlertDialog(
                title: const Text('Sign out?'),
                content: const Text('This clears the session stored on this device. Your access token remains valid on the server until it expires.'),
                actions: [
                  TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Cancel')),
                  FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Sign out')),
                ],
              ),
            );
            if (ok == true && context.mounted) {
              await context.read<AppState>().signOut();
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Signed out.')));
              }
            }
          },
          icon: Icon(Icons.logout, color: scheme.error),
          label: Text('Sign out', style: TextStyle(color: scheme.error)),
        ),
      ],
    ]);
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
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    final p = context.read<AppState>().profile;
    _name = TextEditingController(text: p.name);
    _email = TextEditingController(text: p.email);
    _phone = TextEditingController(text: p.phone);
  }

  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _phone.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await context.read<AppState>().updateProfile(UserProfile(
            name: _name.text.trim(),
            email: _email.text.trim(),
            phone: _phone.text.trim(),
          ));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Profile saved.')));
      Navigator.of(context).pop();
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e is ApiException ? e.userMessage : 'Could not save your profile.');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Edit profile')),
      body: AppPage(
        child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
          const StatusBanner(message: 'Name and phone are saved to your backend account. Email is the sign-in identity and cannot be changed here.', icon: Icons.info_outline),
          const SizedBox(height: AppSpacing.md),
          if (_error != null) ...[
            StatusBanner(message: _error!, icon: Icons.error_outline, color: Theme.of(context).colorScheme.error),
            const SizedBox(height: AppSpacing.md),
          ],
          Form(
            key: _form,
            child: Column(children: [
              TextFormField(controller: _name, decoration: const InputDecoration(labelText: 'Full name', prefixIcon: Icon(Icons.person_outline)), validator: (v) => (v == null || v.trim().length < 2) ? 'Enter your name' : null),
              const SizedBox(height: AppSpacing.md),
              TextFormField(controller: _email, enabled: false, decoration: const InputDecoration(labelText: 'Email (read-only)', prefixIcon: Icon(Icons.email_outlined))),
              const SizedBox(height: AppSpacing.md),
              TextFormField(controller: _phone, decoration: const InputDecoration(labelText: 'Mobile number', prefixIcon: Icon(Icons.phone_outlined)), keyboardType: TextInputType.phone, validator: (v) => (v != null && v.trim().length > 32) ? 'Keep the number under 32 characters' : null),
              const SizedBox(height: AppSpacing.lg),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: _saving ? null : _save,
                  child: _saving ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Save changes'),
                ),
              ),
            ]),
          ),
        ]),
      ),
    );
  }
}

class ChangePasswordScreen extends StatefulWidget {
  const ChangePasswordScreen({super.key});

  @override
  State<ChangePasswordScreen> createState() => _ChangePasswordScreenState();
}

class _ChangePasswordScreenState extends State<ChangePasswordScreen> {
  final _form = GlobalKey<FormState>();
  final _current = TextEditingController();
  final _next = TextEditingController();
  final _confirm = TextEditingController();
  bool _obscure = true;
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _current.dispose();
    _next.dispose();
    _confirm.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await context.read<AppState>().changePassword(
            currentPassword: _current.text,
            newPassword: _next.text,
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Password changed.')));
      Navigator.of(context).pop();
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e is ApiException ? e.userMessage : 'Could not change the password.');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Change password')),
      body: AppPage(
        child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
          const StatusBanner(message: 'Use at least 8 characters. Other devices may stay signed in until their current access token expires.', icon: Icons.info_outline),
          const SizedBox(height: AppSpacing.md),
          if (_error != null) ...[
            StatusBanner(message: _error!, icon: Icons.error_outline, color: Theme.of(context).colorScheme.error),
            const SizedBox(height: AppSpacing.md),
          ],
          Form(
            key: _form,
            child: Column(children: [
              TextFormField(controller: _current, obscureText: _obscure, decoration: const InputDecoration(labelText: 'Current password', prefixIcon: Icon(Icons.lock_outline)), validator: (v) => (v == null || v.isEmpty) ? 'Enter your current password' : null),
              const SizedBox(height: AppSpacing.md),
              TextFormField(controller: _next, obscureText: _obscure, decoration: InputDecoration(labelText: 'New password', prefixIcon: const Icon(Icons.lock_reset_outlined), suffixIcon: IconButton(tooltip: _obscure ? 'Show passwords' : 'Hide passwords', icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined), onPressed: () => setState(() => _obscure = !_obscure))), validator: (v) => (v == null || v.length < 8) ? 'Use at least 8 characters' : (v.length > 128 ? 'Use at most 128 characters' : null)),
              const SizedBox(height: AppSpacing.md),
              TextFormField(controller: _confirm, obscureText: _obscure, decoration: const InputDecoration(labelText: 'Confirm new password', prefixIcon: Icon(Icons.lock_reset_outlined)), validator: (v) => v == _next.text ? null : 'Passwords do not match'),
              const SizedBox(height: AppSpacing.lg),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: _saving ? null : _submit,
                  child: _saving ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Change password'),
                ),
              ),
            ]),
          ),
        ]),
      ),
    );
  }
}

class BackendConnectionScreen extends StatefulWidget {
  const BackendConnectionScreen({super.key});

  @override
  State<BackendConnectionScreen> createState() => _BackendConnectionScreenState();
}

class _BackendConnectionScreenState extends State<BackendConnectionScreen> {
  late final TextEditingController _ctrl;
  String? _message;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _ctrl = TextEditingController(text: context.read<AppState>().apiBaseUrl);
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await context.read<AppState>().setApiBaseUrl(_ctrl.text);
      if (!mounted) return;
      setState(() => _message = 'Saved. Reopen a screen to load data from the new address.');
    } catch (e) {
      if (!mounted) return;
      setState(() => _message = e is ApiException ? e.userMessage : 'Could not save the address.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final canEdit = state.canEditBaseUrl;
    return Scaffold(
      appBar: AppBar(title: const Text('Backend connection')),
      body: AppPage(
        child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
          StatusBanner(
            message: 'Environment: ${state.envLabel}. ${canEdit ? 'In development you can point the app at another local server.' : 'This address is set by the build configuration and cannot be changed here.'}',
            icon: Icons.info_outline,
          ),
          const SizedBox(height: AppSpacing.md),
          TextField(
            controller: _ctrl,
            enabled: canEdit,
            keyboardType: TextInputType.url,
            decoration: const InputDecoration(labelText: 'API base URL', hintText: 'http://10.0.2.2:8000/api/v1'),
          ),
          const SizedBox(height: AppSpacing.md),
          if (canEdit)
            FilledButton(
              onPressed: _busy ? null : _save,
              child: Text(_busy ? 'Saving…' : 'Save'),
            ),
          if (_message != null) Padding(padding: const EdgeInsets.only(top: AppSpacing.sm), child: Text(_message!)),
          const SizedBox(height: AppSpacing.md),
          const Text('Examples (development):\n'
              '• Android emulator: http://10.0.2.2:8000/api/v1\n'
              '• Physical Android device with adb reverse: http://127.0.0.1:8000/api/v1\n'
              '• Flutter web on this laptop: http://127.0.0.1:8000/api/v1'),
        ]),
      ),
    );
  }
}

class AboutScreen extends StatelessWidget {
  const AboutScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('About')),
      body: AppPage(
        child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.lg),
              child: Column(children: [
                Container(width: 72, height: 72, decoration: BoxDecoration(color: Theme.of(context).colorScheme.primary, borderRadius: BorderRadius.circular(20)), child: Icon(Icons.directions_bus_rounded, color: Theme.of(context).colorScheme.onPrimary, size: 40)),
                const SizedBox(height: AppSpacing.md),
                Text('Smart MSRTC', style: Theme.of(context).textTheme.headlineSmall),
                const SizedBox(height: 4),
                Text('Passenger application', style: Theme.of(context).textTheme.bodyMedium),
                const SizedBox(height: 4),
                Text('Version 1.0.0', style: Theme.of(context).textTheme.bodySmall),
              ]),
            ),
          ),
          const SizedBox(height: AppSpacing.md),
          const Card(
            child: Padding(
              padding: EdgeInsets.all(AppSpacing.md),
              child: Text('Smart MSRTC is a passenger travel companion for Maharashtra State Road Transport services. Route, stop, journey and fare data come from the Smart MSRTC backend where it has recorded them. Live availability, live GPS and payments are not connected.'),
            ),
          ),
        ]),
      ),
    );
  }
}
