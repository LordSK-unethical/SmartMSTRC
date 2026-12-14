import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../shared/widgets/common_widgets.dart';
import 'register_screen.dart';
import 'forgot_password_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _form = GlobalKey<FormState>();
  final _id = TextEditingController();
  final _pw = TextEditingController();
  bool _obscure = true;
  bool _loading = false;
  String? _error;

  @override
  void dispose() { _id.dispose(); _pw.dispose(); super.dispose(); }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    setState(() { _loading = true; _error = null; });
    await Future<void>.delayed(const Duration(milliseconds: 700));
    if (!mounted) return;
    // Prototype: local validation only, no real auth.
    context.read<AppState>().signInDemo(identifier: _id.text.trim());
    setState(() => _loading = false);
    showDialog<void>(context: context, builder: (c) => AlertDialog(
      title: const Text('Prototype sign-in'),
      content: const Text('This is a UI/UX prototype. No real account was authenticated and no server was contacted. A local demo session has been created so you can review signed-in screens.'),
      actions: [FilledButton(onPressed: () { Navigator.pop(c); Navigator.of(context).pop(); }, child: const Text('Continue'))],
    ));
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Sign in')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        const SizedBox(height: AppSpacing.md),
        Center(child: Container(width: 72, height: 72, decoration: BoxDecoration(color: scheme.primary, borderRadius: BorderRadius.circular(20)), child: const Icon(Icons.directions_bus_rounded, color: Colors.white, size: 40))),
        const SizedBox(height: AppSpacing.md),
        Text('Welcome back', textAlign: TextAlign.center, style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: 4),
        Text('Sign in to your Smart MSRTC account', textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant)),
        const SizedBox(height: AppSpacing.lg),
        const StatusBanner(message: 'Prototype only: no real authentication or server connection.', icon: Icons.info_outline),
        const SizedBox(height: AppSpacing.md),
        if (_error != null) ...[StatusBanner(message: _error!, icon: Icons.error_outline, color: scheme.error), const SizedBox(height: AppSpacing.md)],
        Form(key: _form, child: Column(children: [
          TextFormField(controller: _id, decoration: const InputDecoration(labelText: 'Email or mobile number', prefixIcon: Icon(Icons.person_outline)), keyboardType: TextInputType.emailAddress, validator: (v) => (v == null || v.trim().length < 4) ? 'Enter your email or mobile number' : null),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _pw, obscureText: _obscure, decoration: InputDecoration(labelText: 'Password', prefixIcon: const Icon(Icons.lock_outline), suffixIcon: IconButton(icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined), onPressed: () => setState(() => _obscure = !_obscure))), validator: (v) => (v == null || v.length < 6) ? 'Enter your password (min 6 characters)' : null),
          Align(alignment: Alignment.centerRight, child: TextButton(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ForgotPasswordScreen())), child: const Text('Forgot password?'))),
          const SizedBox(height: AppSpacing.sm),
          SizedBox(width: double.infinity, child: FilledButton(onPressed: _loading ? null : _submit, child: _loading ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Sign in'))),
        ])),
        const SizedBox(height: AppSpacing.md),
        Row(mainAxisAlignment: MainAxisAlignment.center, children: [const Text("Don't have an account?"), TextButton(onPressed: () => Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const RegisterScreen())), child: const Text('Register'))]),
      ])),
    );
  }
}
