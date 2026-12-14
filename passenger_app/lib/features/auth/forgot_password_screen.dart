import 'package:flutter/material.dart';

import '../../core/design_system/app_tokens.dart';
import '../../shared/widgets/common_widgets.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});
  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _ctrl = TextEditingController();
  final _form = GlobalKey<FormState>();
  bool _loading = false;
  @override
  void dispose() { _ctrl.dispose(); super.dispose(); }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    setState(() => _loading = true);
    await Future<void>.delayed(const Duration(milliseconds: 600));
    if (!mounted) return;
    setState(() => _loading = false);
    showDialog<void>(context: context, builder: (c) => AlertDialog(
      title: const Text('Prototype only'),
      content: const Text('Password recovery is not connected in this prototype. No email or SMS was sent. In the real app, a secure reset flow will be used.'),
      actions: [FilledButton(onPressed: () => Navigator.pop(c), child: const Text('OK'))],
    ));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Reset password')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        Text('Forgot your password?', style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: AppSpacing.xs),
        Text('Enter your email or mobile number and we\'ll explain the next step.', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
        const SizedBox(height: AppSpacing.md),
        const StatusBanner(message: 'No real recovery message will be sent. This is a UI prototype.', icon: Icons.info_outline),
        const SizedBox(height: AppSpacing.lg),
        Form(key: _form, child: Column(children: [
          TextFormField(controller: _ctrl, decoration: const InputDecoration(labelText: 'Email or mobile number', prefixIcon: Icon(Icons.contact_mail_outlined)), validator: (v) => (v == null || v.trim().length < 4) ? 'Enter your email or mobile number' : null),
          const SizedBox(height: AppSpacing.lg),
          SizedBox(width: double.infinity, child: FilledButton(onPressed: _loading ? null : _submit, child: _loading ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Continue'))),
        ])),
      ])),
    );
  }
}
