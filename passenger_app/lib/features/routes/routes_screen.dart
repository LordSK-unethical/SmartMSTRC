import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../app/theme/app_theme.dart';
import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../shared/models/models.dart';
import '../../shared/widgets/common_widgets.dart';
import 'route_detail_screen.dart';

/// Paginated route browser backed by GET /routes.
/// The API envelope's pagination total is consumed by the client layer only
/// as data; "has more" is inferred from page fill (see ApiClient).
class RoutesScreen extends StatefulWidget {
  const RoutesScreen({super.key, this.embedded = false});

  /// True when hosted as a shell tab (shell provides the AppBar).
  final bool embedded;

  @override
  State<RoutesScreen> createState() => _RoutesScreenState();
}

class _RoutesScreenState extends State<RoutesScreen> {
  final _search = TextEditingController();
  final _district = TextEditingController();
  final _scroll = ScrollController();
  final List<RouteSummary> _routes = [];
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
      final data = await api.get('/routes', query: {
        'page': '$_page',
        'limit': '$_pageSize',
        if (_search.text.trim().isNotEmpty) 'search': _search.text.trim(),
        if (_district.text.trim().isNotEmpty) 'district': _district.text.trim(),
      });
      final items = [
        for (final e in asList(data)) RouteSummary.fromJson(asMap(e))
      ];
      if (!mounted) return;
      setState(() {
        _routes.addAll(items);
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
    _routes.clear();
    _page = 1;
    _hasMore = true;
    _loadMore();
  }

  @override
  Widget build(BuildContext context) {
    final Widget body = Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _search,
                  decoration: const InputDecoration(
                    labelText: 'Search routes (name or place)',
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
        Expanded(
          child: _buildBody(),
        ),
      ],
    );
    if (widget.embedded) return body;
    return Scaffold(appBar: AppBar(title: const Text('Routes')), body: body);
  }

  Widget _buildBody() {
    if (_routes.isEmpty && _loading) {
      return const LoadingView(message: 'Loading routes…');
    }
    if (_routes.isEmpty && _error != null) {
      return ErrorView(message: _error!, onRetry: _refresh);
    }
    if (_routes.isEmpty) {
      return const EmptyView(
        icon: Icons.route_outlined,
        title: 'No routes found',
        message: 'Try a different search term or clear the filters.',
      );
    }
    return ListView.builder(
      controller: _scroll,
      itemCount: _routes.length + (_loading || _hasMore ? 1 : 0),
      itemBuilder: (context, index) {
        if (index >= _routes.length) {
          return const Padding(
            padding: EdgeInsets.all(16),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        final route = _routes[index];
        return Card(
          child: ListTile(
            leading: const Icon(Icons.directions_bus_outlined,
                color: AppTheme.primary),
            title: Text(route.title),
            subtitle: Text([
              if (route.routeType != null) route.routeType!,
              if (route.stopCount != null) '${route.stopCount} stops',
              if (route.routeDistanceKm != null)
                '${route.routeDistanceKm!.toStringAsFixed(0)} km',
              if (route.completenessStatus != null) route.completenessStatus!,
            ].join(' • ')),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute(
                  builder: (_) => RouteDetailScreen(routeId: route.routeId)),
            ),
          ),
        );
      },
    );
  }
}
