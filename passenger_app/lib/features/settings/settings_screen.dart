import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/app_state.dart';
import '../../core/design_system/app_tokens.dart';
import '../../shared/widgets/common_widgets.dart';
import '../onboarding/language_screen.dart';
import '../help/help_screen.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: AppPage(
        child: ListView(
          padding: const EdgeInsets.all(AppSpacing.page),
          children: [
            Text('Appearance', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            Card(child: Column(children: [
              RadioListTile<ThemeMode>(value: ThemeMode.system, groupValue: state.themeMode, onChanged: (v) => context.read<AppState>().setThemeMode(v!), title: const Text('System default'), subtitle: const Text('Match device appearance')),
              const Divider(height: 1),
              RadioListTile<ThemeMode>(value: ThemeMode.light, groupValue: state.themeMode, onChanged: (v) => context.read<AppState>().setThemeMode(v!), title: const Text('Light')),
              const Divider(height: 1),
              RadioListTile<ThemeMode>(value: ThemeMode.dark, groupValue: state.themeMode, onChanged: (v) => context.read<AppState>().setThemeMode(v!), title: const Text('Dark')),
            ])),
            const SizedBox(height: AppSpacing.lg),
            Text('Language', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            Card(child: ListTile(
              leading: const Icon(Icons.language),
              title: const Text('App language'),
              subtitle: Text(state.locale.languageCode == 'mr' ? 'मराठी (Marathi) — partial prototype labels' : 'English'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const LanguageScreen(popOnDone: true))),
            )),
            const SizedBox(height: AppSpacing.lg),
            Text('Notifications', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            Card(child: Column(children: [
              SwitchListTile(value: true, onChanged: (_) => _prototypeMsg(context), title: const Text('Service updates'), subtitle: const Text('Demo toggle — no real notifications connected')),
              const Divider(height: 1),
              SwitchListTile(value: false, onChanged: (_) => _prototypeMsg(context), title: const Text('Promotions'), subtitle: const Text('Demo toggle')),
            ])),
            const SizedBox(height: AppSpacing.lg),
            Text('Accessibility', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            const Card(child: Padding(padding: EdgeInsets.all(AppSpacing.md), child: Text('This prototype uses readable text sizes, high-contrast theme tokens, and standard Flutter semantics. Use your device text-size settings for larger text.'))),
            const SizedBox(height: AppSpacing.lg),
            Text('About & support', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: AppSpacing.sm),
            Card(child: ListTile(leading: const Icon(Icons.help_outline), title: const Text('Help & support'), trailing: const Icon(Icons.chevron_right), onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const HelpScreen())))),
            const SizedBox(height: AppSpacing.lg),
            const StatusBanner(message: 'Settings are stored locally on this device for the prototype. No account/server sync.', icon: Icons.info_outline),
          ],
        ),
      ),
    );
  }

  static void _prototypeMsg(BuildContext context) {
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Demo preference only — no real notification service connected.')));
  }
}
