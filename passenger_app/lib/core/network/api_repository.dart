import '../errors/api_exception.dart';
import '../../shared/models/models.dart';
import 'api_client.dart';

/// Typed access to the backend endpoints used by the passenger app.
///
/// Endpoint paths and query names follow backend/app/api/v1/endpoints/*.py.
/// Only read paths are public; tickets and profile calls are authenticated.
/// Unexpected payload shapes surface as [ApiException], never as cast errors.
class ApiRepository {
  ApiRepository(this.client);

  final ApiClient client;

  static String _segment(String id) => Uri.encodeComponent(id);

  static String? _text(String? value) {
    final trimmed = value?.trim();
    return (trimmed == null || trimmed.isEmpty) ? null : trimmed;
  }

  static Map<String, dynamic> _expectMap(Object? data) {
    if (data is Map<String, dynamic>) return data;
    throw ApiException('Unexpected response from the server.');
  }

  static List<Map<String, dynamic>> _expectList(Object? data) {
    if (data is! List) throw ApiException('Unexpected response from the server.');
    return data.whereType<Map<String, dynamic>>().toList();
  }

  // Routes ------------------------------------------------------------------

  Future<List<RouteSummary>> listRoutes({String? search, int page = 1, int limit = 50}) async {
    final data = await client.get('/routes', query: {
      'search': _text(search),
      'page': '$page',
      'limit': '$limit',
    });
    return _expectList(data).map(RouteSummary.fromJson).toList();
  }

  Future<RouteDetail> getRoute(String routeId) async {
    final data = await client.get('/routes/${_segment(routeId)}');
    return RouteDetail.fromJson(_expectMap(data));
  }

  /// Ordered stop sequence. Repeated stops keep their own sequence numbers.
  Future<List<RouteStopItem>> getRouteStops(String routeId) async {
    final data = await client.get('/routes/${_segment(routeId)}/stops');
    return _expectList(_expectMap(data)['stops']).map(RouteStopItem.fromJson).toList();
  }

  // Stops -------------------------------------------------------------------

  Future<List<StopSummary>> listStops({String? search, int page = 1, int limit = 50}) async {
    final data = await client.get('/stops', query: {
      'search': _text(search),
      'page': '$page',
      'limit': '$limit',
    });
    return _expectList(data).map(StopSummary.fromJson).toList();
  }

  /// Case-insensitive partial-name search. [query] must not be blank.
  Future<List<StopSummary>> searchStops(String query, {int limit = 20}) async {
    final q = _text(query);
    if (q == null) return const [];
    final data = await client.get('/stops/search', query: {'q': q, 'limit': '$limit'});
    return _expectList(data).map(StopSummary.fromJson).toList();
  }

  Future<StopDetail> getStop(String stopId) async {
    final data = await client.get('/stops/${_segment(stopId)}');
    return StopDetail.fromJson(_expectMap(data));
  }

  // Journeys ----------------------------------------------------------------

  /// Plans journeys between two place names (exact, case-insensitive stop
  /// names). [legs] is 1 (direct only) or 2 (direct plus one transfer).
  Future<JourneysData> planJourneys({
    required String from,
    required String to,
    int legs = 2,
    int limit = 10,
  }) async {
    final data = await client.get('/journeys', query: {
      'from': from.trim(),
      'to': to.trim(),
      'legs': '$legs',
      'limit': '$limit',
    });
    return JourneysData.fromJson(_expectMap(data));
  }

  // Fares -------------------------------------------------------------------

  /// Observed fares. The backend filters by place **names**; callers that need
  /// an exact stop pair must also check the returned stop IDs.
  Future<List<FareSummary>> listFares({
    String? routeId,
    String? origin,
    String? destination,
    int limit = 50,
  }) async {
    final data = await client.get('/fares', query: {
      'route_id': _text(routeId),
      'origin': _text(origin),
      'destination': _text(destination),
      'page': '1',
      'limit': '$limit',
    });
    return _expectList(data).map(FareSummary.fromJson).toList();
  }

  // Headcount (public; currently simulated demo data) ------------------------

  Future<List<HeadcountSnapshot>> listDemoHeadcounts() async {
    final data = await client.get('/headcount');
    return _expectList(data).map(HeadcountSnapshot.fromJson).toList();
  }

  Future<HeadcountSnapshot> getDemoHeadcount(String tripId) async {
    final data = await client.get('/headcount/${_segment(tripId)}');
    return HeadcountSnapshot.fromJson(_expectMap(data));
  }

  /// Deterministic demo preview explicitly associated with a route id.
  /// The returned record stays labelled demo (`isDemo`) — it is a preview,
  /// not a real trip on that route.
  Future<HeadcountSnapshot> getDemoHeadcountPreview(String routeId) async {
    final data = await client.get('/headcount/demo-preview', query: {'route_id': routeId});
    return HeadcountSnapshot.fromJson(_expectMap(data));
  }

  // Districts (public browse) ------------------------------------------------

  Future<List<DistrictSummary>> listDistricts({String? search, int limit = 50}) async {
    final data = await client.get('/districts', query: {
      'search': _text(search),
      'page': '1',
      'limit': '$limit',
    });
    return _expectList(data).map(DistrictSummary.fromJson).toList();
  }

  Future<List<RouteSummary>> listDistrictRoutes(String districtId, {int limit = 50}) async {
    final data = await client.get('/districts/${_segment(districtId)}/routes', query: {
      'page': '1',
      'limit': '$limit',
    });
    return _expectList(data).map(RouteSummary.fromJson).toList();
  }

  // Authentication and profile ---------------------------------------------

  Future<AuthSession> login({required String email, required String password}) async {
    final data = await client.post('/auth/login', body: {'email': email, 'password': password});
    final session = AuthSession.fromJson(_expectMap(data));
    if (session.accessToken.isEmpty) {
      throw ApiException('Unexpected response from the server.');
    }
    return session;
  }

  Future<AuthUser> register({
    required String email,
    required String password,
    String? fullName,
    String? phone,
  }) async {
    final data = await client.post('/auth/register', body: {
      'email': email,
      'password': password,
      if (_text(fullName) != null) 'full_name': _text(fullName),
      if (_text(phone) != null) 'phone': _text(phone),
    });
    return AuthUser.fromJson(_expectMap(data));
  }

  Future<AuthUser> me() async {
    final data = await client.get('/auth/me', authenticated: true);
    return AuthUser.fromJson(_expectMap(data));
  }

  /// Updates only `full_name` and `phone`; the backend rejects any other field.
  Future<AuthUser> updateMe({String? fullName, String? phone}) async {
    final body = <String, dynamic>{
      if (fullName != null) 'full_name': fullName.trim(),
      if (phone != null) 'phone': phone.trim(),
    };
    final data = await client.patch('/auth/me', body: body, authenticated: true);
    return AuthUser.fromJson(_expectMap(data));
  }

  Future<void> changePassword({
    required String currentPassword,
    required String newPassword,
  }) async {
    await client.post('/auth/change-password', authenticated: true, body: {
      'current_password': currentPassword,
      'new_password': newPassword,
    });
  }

  /// Best-effort server call. The backend only ends the client-side session:
  /// access tokens are stateless and stay valid until they expire.
  Future<void> logout() async {
    try {
      await client.post('/auth/logout', authenticated: true);
    } on ApiException {
      // The local session is cleared by the caller regardless of this result.
    }
  }

  // Tickets (authenticated; the backend needs its PostgreSQL provider) -------

  Future<List<TicketRecord>> listMyTickets({int limit = 50}) async {
    final data = await client.get('/tickets/mine', authenticated: true, query: {
      'page': '1',
      'limit': '$limit',
    });
    return _expectList(data).map(TicketRecord.fromJson).toList();
  }

  /// Issues a record priced from an observed fare. No payment is taken.
  Future<TicketRecord> issueTicket({required String fareId, int adultCount = 1}) async {
    final data = await client.post('/tickets', authenticated: true, body: {
      'fare_id': fareId,
      'adult_count': adultCount,
    });
    return TicketRecord.fromJson(_expectMap(data));
  }

  Future<TicketRecord> cancelTicket(String ticketId) async {
    final data = await client.patch('/tickets/${_segment(ticketId)}/cancel', authenticated: true);
    return TicketRecord.fromJson(_expectMap(data));
  }
}
