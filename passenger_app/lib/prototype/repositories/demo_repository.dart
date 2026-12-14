import '../data/demo_data.dart';

/// Local in-memory repository over [DemoData].
/// Swap with real API repositories later without touching UI widgets.
class DemoRepository {
  const DemoRepository();

  List<DemoStop> searchStops(String query, {String? district}) {
    final q = query.trim().toLowerCase();
    final d = (district ?? '').trim().toLowerCase();
    return DemoData.stops.where((s) {
      final matchesQ = q.isEmpty ||
          s.name.toLowerCase().contains(q) ||
          (s.nameMr ?? '').contains(query.trim()) ||
          (s.district ?? '').toLowerCase().contains(q);
      final matchesD = d.isEmpty || (s.district ?? '').toLowerCase().contains(d);
      return matchesQ && matchesD;
    }).toList();
  }

  DemoStop? stopById(String id) {
    for (final s in DemoData.stops) {
      if (s.id == id) return s;
    }
    return null;
  }

  DemoStop? stopByName(String name) {
    final n = name.trim().toLowerCase();
    for (final s in DemoData.stops) {
      if (s.name.toLowerCase() == n) return s;
    }
    for (final s in DemoData.stops) {
      if (s.name.toLowerCase().contains(n) || n.contains(s.name.toLowerCase())) {
        return s;
      }
    }
    return null;
  }

  List<DemoRoute> searchRoutes(String query) {
    final q = query.trim().toLowerCase();
    if (q.isEmpty) return List.of(DemoData.routes);
    return DemoData.routes.where((r) {
      return r.name.toLowerCase().contains(q) ||
          r.origin.toLowerCase().contains(q) ||
          r.destination.toLowerCase().contains(q) ||
          r.id.toLowerCase().contains(q) ||
          (r.originDistrict ?? '').toLowerCase().contains(q) ||
          (r.destinationDistrict ?? '').toLowerCase().contains(q);
    }).toList();
  }

  DemoRoute? routeById(String id) {
    for (final r in DemoData.routes) {
      if (r.id == id) return r;
    }
    return null;
  }

  List<DemoRoute> routesServingStop(String stopName) {
    final n = stopName.trim().toLowerCase();
    return DemoData.routes
        .where((r) => r.stops.any((s) => s.toLowerCase() == n))
        .toList();
  }

  /// Local journey planning over demo routes (direct + one-transfer).
  /// Clearly demonstration-only: no schedules, no fares, no availability.
  List<DemoJourneyPlan> planJourney(String from, String to, {int maxLegs = 2}) {
    final origin = from.trim().toLowerCase();
    final dest = to.trim().toLowerCase();
    if (origin.isEmpty || dest.isEmpty || origin == dest) return const [];
    final results = <DemoJourneyPlan>[];

    // Direct.
    for (final r in DemoData.routes) {
      final names = r.stops.map((s) => s.toLowerCase()).toList();
      final oi = names.indexWhere((n) => n == origin || n.contains(origin) || origin.contains(n));
      final di = names.indexWhere((n) => n == dest || n.contains(dest) || dest.contains(n));
      if (oi >= 0 && di > oi) {
        results.add(DemoJourneyPlan(
          legs: [
            DemoJourneyLeg(
              route: r,
              boarding: r.stops[oi],
              alighting: r.stops[di],
              intermediate: r.stops.sublist(oi + 1, di),
            ),
          ],
        ));
      }
    }
    if (maxLegs < 2) return results;

    // One transfer.
    for (final a in DemoData.routes) {
      final aNames = a.stops.map((s) => s.toLowerCase()).toList();
      final oi = aNames.indexWhere((n) => n == origin || n.contains(origin) || origin.contains(n));
      if (oi < 0) continue;
      for (var ti = oi + 1; ti < a.stops.length; ti++) {
        final transfer = a.stops[ti];
        final tLower = transfer.toLowerCase();
        if (tLower == dest) continue;
        for (final b in DemoData.routes) {
          if (b.id == a.id) continue;
          final bNames = b.stops.map((s) => s.toLowerCase()).toList();
          final bti = bNames.indexWhere((n) => n == tLower);
          final di = bNames.indexWhere((n) => n == dest || n.contains(dest) || dest.contains(n));
          if (bti >= 0 && di > bti) {
            results.add(DemoJourneyPlan(
              legs: [
                DemoJourneyLeg(
                  route: a,
                  boarding: a.stops[oi],
                  alighting: transfer,
                  intermediate: a.stops.sublist(oi + 1, ti),
                ),
                DemoJourneyLeg(
                  route: b,
                  boarding: transfer,
                  alighting: b.stops[di],
                  intermediate: b.stops.sublist(bti + 1, di),
                ),
              ],
            ));
          }
        }
      }
    }

    // De-duplicate by signature and prefer direct.
    final seen = <String>{};
    final unique = <DemoJourneyPlan>[];
    for (final p in results) {
      final sig = p.legs.map((l) => '${l.route.id}:${l.boarding}>${l.alighting}').join('|');
      if (seen.add(sig)) unique.add(p);
    }
    unique.sort((a, b) => a.legs.length.compareTo(b.legs.length));
    return unique;
  }
}

class DemoJourneyPlan {
  const DemoJourneyPlan({required this.legs});
  final List<DemoJourneyLeg> legs;
  int get legCount => legs.length;
  bool get isDirect => legs.length == 1;
  String? get transferStop => isDirect ? null : legs.first.alighting;
}

class DemoJourneyLeg {
  const DemoJourneyLeg({
    required this.route,
    required this.boarding,
    required this.alighting,
    this.intermediate = const [],
  });
  final DemoRoute route;
  final String boarding;
  final String alighting;
  final List<String> intermediate;
}
