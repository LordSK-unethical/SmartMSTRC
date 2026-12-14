import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import 'stop_detail_screen.dart';

/// Stop discovery backed by GET /stops (+ /stops/search when querying).
class StopsScreen extends StatefulWidget {
  const StopsScreen({super.key, this.embedded = false});

  /// When true the screen renders without its own Scaffold/AppBar (used as a
  /// tab inside the main shell, which provides the chrome).
  final bool embedded;

  @override
  State<StopsScreen> createState() => _StopsScreenState();
}

class _StopsScreenState extends State<StopsScreen> {
  final _search = TextEditingController();
  final _district = TextEditingController();
  final _scroll = ScrollController();
  final List<StopSummary> _stops = [];
  int _page = 1;
  bool _loading = false;
  bool _hasMore = true;
  String? _error;

  static const int _pageSize = 20;

  @override
  void initState() {
    super.initState();
    _scroll.addListener(() {
      if (_scroll.position.pixels >= _scroll.position.maxScrollExtent - 200 &&
          !_loading &&
          _hasMore) {
        _loadMore();
      }
    });
    _loadMore();
  }

  @override
  void dispose() {
    _search.dispose();
    _district.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _loadMore() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final query = _search.text.trim();
      final district = _district.text.trim();
      final path = query.isEmpty ? '/stops' : '/stops/search';
      final data = await api.get(path, query: {
        'page': '$_page',
        'limit': '$_pageSize',
        if (query.isNotEmpty) 'q': query,
        if (district.isNotEmpty) 'district': district,
      });
      final items = [
        for (final e in asList(data)) StopSummary.fromJson(asMap(e))
      ];
      if (!mounted) return;
      setState(() {
        _stops.addAll(items);
        _hasMore = items.length == _pageSize;
        _page++;
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.userMessage);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _refresh() {
    _stops.clear();
    _page = 1;
    _hasMore = true;
    _loadMore();
  }

  Widget _body() {
    if (_stops.isEmpty && _loading) {
      return const LoadingView(message: 'Loading stops…');
    }
    if (_stops.isEmpty && _error != null) {
      return ErrorView(message: _error!, onRetry: _refresh);
    }
    if (_stops.isEmpty) {
      return const EmptyView(
        icon: Icons.location_on_outlined,
        title: 'No stops found',
        message: 'Try another name, or clear the district filter.',
      );
    }
    return ListView.builder(
      controller: _scroll,
      itemCount: _stops.length + (_loading || _hasMore ? 1 : 0),
      itemBuilder: (context, index) {
        if (index >= _stops.length) {
          return const Padding(
            padding: EdgeInsets.all(16),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        final stop = _stops[index];
        return Card(
          child: ListTile(
            leading:
                const Icon(Icons.location_on_outlined, color: AppTheme.primary),
            title: Text(stop.displayName),
            subtitle: Text([
              if (stop.district != null) stop.district!,
              if (stop.cityOrTown != null) stop.cityOrTown!,
              stop.coordinateStatus ?? '',
            ].join(' • ')),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute(
                  builder: (_) => StopDetailScreen(stopId: stop.stopId)),
            ),
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final body = Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _search,
                  decoration: const InputDecoration(
                    labelText: 'Search stops',
                    prefixIcon: Icon(Icons.search),
                  ),
                  onSubmitted: (_) => _refresh(),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: TextField(
                  controller: _district,
                  decoration: const InputDecoration(
                    labelText: 'District (optional)',
                    prefixIcon: Icon(Icons.map_outlined),
                  ),
                  onSubmitted: (_) => _refresh(),
                ),
              ),
            ],
          ),
        ),
        Expanded(child: _body()),
      ],
    );
    if (widget.embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('Stops')), body: body);
  }
}
