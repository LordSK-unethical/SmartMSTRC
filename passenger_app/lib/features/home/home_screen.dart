import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../auth/auth_controller.dart';
import '../journeys/journey_results_screen.dart';
import '../notifications/notifications_screen.dart';
import '../occupancy/occupancy_screen.dart';
import '../routes/routes_screen.dart';
import '../stops/stops_screen.dart';
import '../tickets/tickets_screen.dart';
import '../tracking/live_tracking_screen.dart';

/// Home: journey planner entry point backed by real stop search + /journeys.
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _from = TextEditingController();
  final _to = TextEditingController();
  int _legs = 2;
  List<String> _recent = const [];

  @override
  void initState() {
    super.initState();
    _loadRecent();
  }

  @override
  void dispose() {
    _from.dispose();
    _to.dispose();
    super.dispose();
  }

  Future<void> _loadRecent() async {
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() =>
        _recent = prefs.getStringList('msrtc.recentSearches') ?? const []);
  }

  Future<void> _saveRecent(String from, String to) async {
    final entry = '$from → $to';
    final next = [entry, ..._recent.where((e) => e != entry)].take(5).toList();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList('msrtc.recentSearches', next);
    if (mounted) setState(() => _recent = next);
  }

  void _swap() {
    final a = _from.text;
    _from.text = _to.text;
    _to.text = a;
    setState(() {});
  }

  void _search() {
    final from = _from.text.trim();
    final to = _to.text.trim();
    if (from.isEmpty || to.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter both origin and destination.')),
      );
      return;
    }
    _saveRecent(from, to);
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) =>
            JourneyResultsScreen(from: from, to: to, maxLegs: _legs),
      ),
    );
  }

  void _open(Widget screen) =>
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => screen));

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthController>().user;
    return ListView(
      padding: const EdgeInsets.all(AppTheme.space4),
      children: [
        Text(
          user == null
              ? 'Namaste!'
              : 'Namaste, ${user.fullName ?? user.email}!',
          style: Theme.of(context).textTheme.headlineSmall,
        ),
        const SizedBox(height: 4),
        const Text('Plan your MSRTC journey across Maharashtra.'),
        const SizedBox(height: AppTheme.space6),
        StopPickerField(
          controller: _from,
          label: 'From (current place / stop)',
          icon: Icons.my_location_outlined,
        ),
        const SizedBox(height: AppTheme.space2),
        Align(
          alignment: Alignment.centerLeft,
          child: IconButton.filledTonal(
            tooltip: 'Swap origin and destination',
            icon: const Icon(Icons.swap_vert),
            onPressed: _swap,
          ),
        ),
        StopPickerField(
          controller: _to,
          label: 'To (destination)',
          icon: Icons.flag_outlined,
        ),
        const SizedBox(height: AppTheme.space3),
        SegmentedButton<int>(
          segments: const [
            ButtonSegment(value: 1, label: Text('Direct only')),
            ButtonSegment(value: 2, label: Text('Direct + 1 transfer')),
          ],
          selected: {_legs},
          onSelectionChanged: (s) => setState(() => _legs = s.first),
        ),
        const SizedBox(height: AppTheme.space4),
        FilledButton.icon(
          onPressed: _search,
          icon: const Icon(Icons.search),
          label: const Text('Search journeys'),
        ),
        if (_recent.isNotEmpty) ...[
          const SizedBox(height: AppTheme.space6),
          Text('Recent searches',
              style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: AppTheme.space2),
          Wrap(
            spacing: 8,
            children: [
              for (final entry in _recent)
                ActionChip(
                  label: Text(entry),
                  onPressed: () {
                    final parts = entry.split(' → ');
                    if (parts.length == 2) {
                      _from.text = parts[0];
                      _to.text = parts[1];
                    }
                  },
                ),
            ],
          ),
        ],
        const SizedBox(height: AppTheme.space6),
        Text('Quick access', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: AppTheme.space3),
        _QuickGrid(onOpen: _open, userSignedIn: user != null),
        const SizedBox(height: AppTheme.space6),
        const Card(
          child: ListTile(
            leading: Icon(Icons.info_outline),
            title: Text('About journey results'),
            subtitle: Text(
              'Journeys come from the imported MSRTC dataset. Services and '
              'fares are single-date observations where recorded; the app '
              'labels anything unknown instead of guessing.',
            ),
          ),
        ),
      ],
    );
  }
}

class _QuickGrid extends StatelessWidget {
  const _QuickGrid({required this.onOpen, required this.userSignedIn});

  final void Function(Widget) onOpen;
  final bool userSignedIn;

  @override
  Widget build(BuildContext context) {
    final items = <(IconData, String, Widget)>[
      (Icons.route_outlined, 'Browse routes', const RoutesScreen()),
      (Icons.location_on_outlined, 'Stops', const StopsScreen()),
      (Icons.my_location_outlined, 'Live tracking', const LiveTrackingScreen()),
      (Icons.people_outline, 'Occupancy', const OccupancyScreen()),
      (Icons.confirmation_number_outlined, 'My tickets', const TicketsScreen()),
      (
        Icons.notifications_outlined,
        'Notifications',
        const NotificationsScreen()
      ),
    ];
    return GridView.count(
      crossAxisCount: 3,
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      childAspectRatio: 0.92,
      children: [
        for (final (icon, label, screen) in items)
          Card(
            margin: EdgeInsets.zero,
            child: InkWell(
              borderRadius: BorderRadius.circular(14),
              onTap: () => onOpen(screen),
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(icon, color: AppTheme.primary, size: 28),
                    const SizedBox(height: 8),
                    Text(label, textAlign: TextAlign.center),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }
}

/// Text field with live stop suggestions from GET /stops/search.
///
/// Journey APIs take place *names*, so selecting a suggestion fills the name;
/// free text still works (the backend resolves substrings case-insensitively).
class StopPickerField extends StatefulWidget {
  const StopPickerField({
    super.key,
    required this.controller,
    required this.label,
    required this.icon,
  });

  final TextEditingController controller;
  final String label;
  final IconData icon;

  @override
  State<StopPickerField> createState() => _StopPickerFieldState();
}

class _StopPickerFieldState extends State<StopPickerField> {
  List<StopSummary> _suggestions = const [];
  Timer? _debounce;

  @override
  void dispose() {
    _debounce?.cancel();
    super.dispose();
  }

  void _onChanged(String value) {
    _debounce?.cancel();
    final query = value.trim();
    if (query.length < 2) {
      if (_suggestions.isNotEmpty) setState(() => _suggestions = const []);
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 350), () async {
      try {
        final api = context.read<ApiClient>();
        final data =
            await api.get('/stops/search', query: {'q': query, 'limit': '6'});
        final stops = [
          for (final e in asList(data)) StopSummary.fromJson(asMap(e))
        ];
        if (mounted) setState(() => _suggestions = stops);
      } on ApiException {
        // Suggestions are an aid only; free text remains valid.
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextField(
          controller: widget.controller,
          onChanged: _onChanged,
          decoration: InputDecoration(
            labelText: widget.label,
            prefixIcon: Icon(widget.icon),
          ),
        ),
        if (_suggestions.isNotEmpty)
          Card(
            margin: const EdgeInsets.only(top: 4),
            child: Column(
              children: [
                for (final stop in _suggestions)
                  ListTile(
                    dense: true,
                    leading: const Icon(Icons.location_on_outlined, size: 18),
                    title: Text(stop.displayName),
                    subtitle: Text(
                      [stop.district, stop.cityOrTown]
                          .whereType<String>()
                          .join(' • '),
                    ),
                    onTap: () {
                      widget.controller.text = stop.displayName;
                      setState(() => _suggestions = const []);
                      FocusScope.of(context).unfocus();
                    },
                  ),
              ],
            ),
          ),
      ],
    );
  }
}
