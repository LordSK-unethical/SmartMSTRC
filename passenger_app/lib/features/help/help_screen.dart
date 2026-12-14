import 'package:flutter/material.dart';

import '../../core/design_system/app_tokens.dart';
import '../../shared/widgets/common_widgets.dart';

class HelpScreen extends StatelessWidget {
  const HelpScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Help & support')),
      body: AppPage(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.page),
          children: [
            Text('How can we help?', style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: AppSpacing.xs),
            Text('Answers to common questions about using Smart MSRTC.', style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
            const SizedBox(height: AppSpacing.lg),
            const _FaqItem(q: 'How do I search for a journey?', a: 'On Home, select an origin and destination, then tap Search journeys. Results in this prototype are sample route options.'),
            const _FaqItem(q: 'Are schedules and fares real?', a: 'No. This UI/UX prototype shows sample route information only. Official schedules, fares, and availability are not connected.'),
            const _FaqItem(q: 'Can I book tickets here?', a: 'Not in this prototype. The Tickets section shows demo records to illustrate the design. Real booking and payment are not connected.'),
            const _FaqItem(q: 'Is live bus tracking available?', a: 'Not yet. The tracking screen explains the future feature. No live GPS data is shown.'),
            const _FaqItem(q: 'Do I need an account?', a: 'You can browse as a guest. Sign-in/register screens are prototypes and do not connect to a real server.'),
            const SizedBox(height: AppSpacing.lg),
            Text('Contact & feedback', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            Card(child: Padding(padding: const EdgeInsets.all(AppSpacing.page), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const ListTile(contentPadding: EdgeInsets.zero, leading: Icon(Icons.email_outlined), title: Text('Support email (sample)'), subtitle: Text('support@smartmsrtc.example (not active)')),
              const ListTile(contentPadding: EdgeInsets.zero, leading: Icon(Icons.phone_outlined), title: Text('Helpline (sample)'), subtitle: Text('1800-000-0000 (not active)')),
              const SizedBox(height: AppSpacing.sm),
              FilledButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const FeedbackScreen())), icon: const Icon(Icons.feedback_outlined), label: const Text('Send feedback (demo)')),
            ]))),
          ],
        ),
      ),
    );
  }
}

class _FaqItem extends StatelessWidget {
  const _FaqItem({required this.q, required this.a});
  final String q; final String a;
  @override
  Widget build(BuildContext context) {
    return Card(margin: const EdgeInsets.only(bottom: AppSpacing.xs), child: ExpansionTile(title: Text(q, style: const TextStyle(fontWeight: FontWeight.w600)), children: [Padding(padding: const EdgeInsets.fromLTRB(AppSpacing.md, 0, AppSpacing.md, AppSpacing.md), child: Align(alignment: Alignment.centerLeft, child: Text(a)))]));
  }
}

class FeedbackScreen extends StatefulWidget {
  const FeedbackScreen({super.key});
  @override
  State<FeedbackScreen> createState() => _FeedbackScreenState();
}

class _FeedbackScreenState extends State<FeedbackScreen> {
  final _form = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _msg = TextEditingController();
  String _category = 'General';
  @override
  void dispose() { _name.dispose(); _msg.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Feedback')),
      body: AppPage(child: ListView(padding: const EdgeInsets.all(AppSpacing.page), children: [
        const StatusBanner(message: 'Demo form — your message is not sent anywhere.', icon: Icons.info_outline),
        const SizedBox(height: AppSpacing.md),
        Form(key: _form, child: Column(children: [
          TextFormField(controller: _name, decoration: const InputDecoration(labelText: 'Name (optional)', prefixIcon: Icon(Icons.person_outline))),
          const SizedBox(height: AppSpacing.md),
          DropdownButtonFormField<String>(value: _category, decoration: const InputDecoration(labelText: 'Category', prefixIcon: Icon(Icons.category_outlined)), items: const [DropdownMenuItem(value: 'General', child: Text('General')), DropdownMenuItem(value: 'Journey search', child: Text('Journey search')), DropdownMenuItem(value: 'Routes & stops', child: Text('Routes & stops')), DropdownMenuItem(value: 'Tickets', child: Text('Tickets')), DropdownMenuItem(value: 'App issue', child: Text('App issue'))], onChanged: (v) => setState(() => _category = v ?? 'General')),
          const SizedBox(height: AppSpacing.md),
          TextFormField(controller: _msg, maxLines: 5, decoration: const InputDecoration(labelText: 'Message', alignLabelWithHint: true, prefixIcon: Icon(Icons.message_outlined)), validator: (v) => (v == null || v.trim().length < 10) ? 'Please enter a short message (min 10 characters)' : null),
          const SizedBox(height: AppSpacing.lg),
          SizedBox(width: double.infinity, child: FilledButton(onPressed: () {
            if (!_form.currentState!.validate()) return;
            showDialog<void>(context: context, builder: (c) => AlertDialog(title: const Text('Feedback recorded (demo)'), content: const Text('Thank you. This is a prototype — no message was sent to a server.'), actions: [FilledButton(onPressed: () { Navigator.pop(c); Navigator.pop(context); }, child: const Text('Done'))]));
          }, child: const Text('Submit feedback'))),
        ])),
      ])),
    );
  }
}
