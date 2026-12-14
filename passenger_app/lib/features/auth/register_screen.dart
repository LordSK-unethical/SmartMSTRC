import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../shared/widgets/common_widgets.dart';
import 'login_screen.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});
  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _form = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _pw = TextEditingController();
  final _pw2 = TextEditingController();
  bool _obscure = true;
  bool _agree = false;
  bool _loading = false;

  @override
  void dispose() { _name.dispose(); _email.dispose(); _phone.dispose(); _pw.dispose(); _pw2.dispose(); super.dispose(); }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    if (!_agree) { ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Please accept the terms to continue.'))); return; }
    setState(() => _loading = true);
    await Future<void>.delayed(const Duration(milliseconds: 700));
    if (!mounted) return;
    context.read<AppState>().registerDemo(name: _name.text.trim(), email: _email.text.trim(), phone: _phone.text.trim());
    setState(() => _loading = false);
    showDialog<void>(context: context, builder: (c) => AlertDialog(
      title: const Text('Prototype account created'),
      content: const Text('This is a UI/UX prototype. No real account was created and no server was contacted. A local demo session is active so you can review signed-in screens.'),
      actions: [FilledButton(onPressed: () { Navigator.pop(c); Navigator.of(context).pop(); }, child: const Text('Continue'))],
    ));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Create account')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        Text('Create your account', style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: 4),
        Text('Register to personalise your Smart MSRTC experience.', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
        const SizedBox(height: AppSpacing.md),
        const StatusBanner(message: 'Prototype only: no real registration or server connection.', icon: Icons.info_outline),
        const SizedBox(height: AppSpacing.md),
        Form(key: _form, child: Column(children: [
          TextFormField(controller: _name, decoration: const InputDecoration(labelText: 'Full name', prefixIcon: Icon(Icons.person_outline)), validator: (v) => (v == null || v.trim().length < 2) ? 'Enter your full name' : null),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _email, decoration: const InputDecoration(labelText: 'Email address', prefixIcon: Icon(Icons.email_outlined)), keyboardType: TextInputType.emailAddress, validator: (v) => (v != null && v.contains('@') && v.contains('.')) ? null : 'Enter a valid email address'),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _phone, decoration: const InputDecoration(labelText: 'Mobile number', prefixIcon: Icon(Icons.phone_outlined)), keyboardType: TextInputType.phone, validator: (v) => (v != null && v.trim().length >= 10) ? null : 'Enter a valid mobile number'),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _pw, obscureText: _obscure, decoration: InputDecoration(labelText: 'Password', prefixIcon: const Icon(Icons.lock_outline), suffixIcon: IconButton(icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined), onPressed: () => setState(() => _obscure = !_obscure))), validator: (v) => (v == null || v.length < 8) ? 'Password must be at least 8 characters' : null),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _pw2, obscureText: _obscure, decoration: const InputDecoration(labelText: 'Confirm password', prefixIcon: Icon(Icons.lock_outline)), validator: (v) => v == _pw.text ? null : 'Passwords do not match'),
          const SizedBox(height: AppSpacing.sm),
          CheckboxListTile(value: _agree, onChanged: (v) => setState(() => _agree = v ?? false), controlAffinity: ListTileControlAffinity.leading, contentPadding: EdgeInsets.zero, title: const Text('I agree to the Terms and Privacy Policy (demo)')),
          const SizedBox(height: AppSpacing.sm),
          SizedBox(width: double.infinity, child: FilledButton(onPressed: _loading ? null : _submit, child: _loading ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Create account'))),
        ])),
        const SizedBox(height: AppSpacing.md),
        Row(mainAxisAlignment: MainAxisAlignment.center, children: [const Text('Already have an account?'), TextButton(onPressed: () => Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const LoginScreen())), child: const Text('Sign in'))]),
      ])),
    );
  }
}
