import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/config/app_config.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/widgets/common_widgets.dart';
import '../auth/auth_controller.dart';
import '../auth/login_screen.dart';
import '../auth/register_screen.dart';

/// Profile: account details, profile/password updates, logout, and the
/// backend-connection settings (base URL + live health test).
class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _name = TextEditingController();
  final _phone = TextEditingController();
  final _current = TextEditingController();
  final _next = TextEditingController();
  final _baseUrl = TextEditingController();
  String? _connectionResult;
  bool _testing = false;

  @override
  void initState() {
    super.initState();
    _baseUrl.text = context.read<ApiClient>().baseUrl;
    final user = context.read<AuthController>().user;
    _name.text = user?.fullName ?? '';
    _phone.text = user?.phone ?? '';
  }

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    _current.dispose();
    _next.dispose();
    _baseUrl.dispose();
    super.dispose();
  }

  Future<void> _saveProfile() async {
    final auth = context.read<AuthController>();
    final ok = await auth.updateProfile(
      fullName: _name.text.trim(),
      phone: _phone.text.trim(),
    );
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
          content:
              Text(ok ? 'Profile saved.' : auth.error ?? 'Could not save.')),
    );
  }

  Future<void> _changePassword() async {
    final auth = context.read<AuthController>();
    final ok = await auth.changePassword(_current.text, _next.text);
    if (!mounted) return;
    if (ok) {
      _current.clear();
      _next.clear();
    }
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
          content: Text(ok
              ? 'Password changed.'
              : auth.error ?? 'Could not change password.')),
    );
  }

  Future<void> _applyBaseUrl() async {
    final url = _baseUrl.text.trim();
    if (url.isEmpty) return;
    context.read<ApiClient>().baseUrl = url;
    await AppConfig.saveBaseUrl(url);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Backend URL saved for this device.')),
    );
    setState(() => _connectionResult = null);
  }

  Future<void> _testConnection() async {
    setState(() {
      _testing = true;
      _connectionResult = null;
    });
    try {
      final data = await context.read<ApiClient>().testConnection();
      setState(() => _connectionResult =
          'Connected: ${data['application'] ?? 'Smart MSRTC'} (${data['environment'] ?? 'unknown env'}) — status ${data['status'] ?? 'healthy'}.');
    } on ApiException catch (e) {
      setState(() => _connectionResult = 'Connection failed: ${e.userMessage}');
    } finally {
      if (mounted) setState(() => _testing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthController>();
    final user = auth.user;
    return Scaffold(
      appBar: AppBar(title: const Text('Profile')),
      body: ListView(
        padding: const EdgeInsets.all(AppTheme.space4),
        children: [
          if (user == null) ...[
            const Text('You are signed out.'),
            const SizedBox(height: AppTheme.space3),
            FilledButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const LoginScreen()),
              ),
              child: const Text('Sign in'),
            ),
            const SizedBox(height: AppTheme.space2),
            OutlinedButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const RegisterScreen()),
              ),
              child: const Text('Create account'),
            ),
          ] else ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppTheme.space4),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(user.fullName ?? user.email,
                        style: Theme.of(context).textTheme.titleLarge),
                    const SizedBox(height: 4),
                    Text(user.email),
                    Text(
                        'Role: ${user.role ?? 'passenger'} • Status: ${user.status ?? 'active'}'),
                    if (user.dataSource != null) ...[
                      const SizedBox(height: 8),
                      DataSourceChip(
                          source: user.dataSource == 'mock_provider'
                              ? 'mock'
                              : user.dataSource),
                      if (user.dataSource == 'mock_provider')
                        const Padding(
                          padding: EdgeInsets.only(top: 6),
                          child: Text(
                            'Development mock account — stored only in the dev server memory.',
                            style: TextStyle(fontSize: 12),
                          ),
                        ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: AppTheme.space3),
            TextField(
              controller: _name,
              decoration: const InputDecoration(labelText: 'Full name'),
            ),
            const SizedBox(height: AppTheme.space3),
            TextField(
              controller: _phone,
              keyboardType: TextInputType.phone,
              decoration: const InputDecoration(labelText: 'Phone (optional)'),
            ),
            const SizedBox(height: AppTheme.space3),
            FilledButton(
              onPressed: auth.busy ? null : _saveProfile,
              child: const Text('Save profile'),
            ),
            const SizedBox(height: AppTheme.space6),
            Text('Change password',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppTheme.space3),
            TextField(
              controller: _current,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'Current password'),
            ),
            const SizedBox(height: AppTheme.space3),
            TextField(
              controller: _next,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'New password'),
            ),
            const SizedBox(height: AppTheme.space3),
            OutlinedButton(
              onPressed: auth.busy ? null : _changePassword,
              child: const Text('Change password'),
            ),
            const SizedBox(height: AppTheme.space6),
            OutlinedButton.icon(
              icon: const Icon(Icons.logout),
              label: const Text('Sign out'),
              onPressed: () async {
                final messenger = ScaffoldMessenger.of(context);
                await auth.logout();
                messenger.showSnackBar(
                  const SnackBar(content: Text('Signed out.')),
                );
              },
            ),
          ],
          const SizedBox(height: AppTheme.space6),
          Text('Backend connection',
              style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: AppTheme.space3),
          TextField(
            controller: _baseUrl,
            keyboardType: TextInputType.url,
            decoration: const InputDecoration(
              labelText: 'API base URL',
              helperText:
                  'Android emulator dev host: http://10.0.2.2:8000/api/v1',
            ),
          ),
          const SizedBox(height: AppTheme.space3),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: _applyBaseUrl,
                  child: const Text('Save URL'),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: FilledButton(
                  onPressed: _testing ? null : _testConnection,
                  child: _testing
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2))
                      : const Text('Test connection'),
                ),
              ),
            ],
          ),
          if (_connectionResult != null) ...[
            const SizedBox(height: AppTheme.space3),
            Text(_connectionResult!),
          ],
        ],
      ),
    );
  }
}
