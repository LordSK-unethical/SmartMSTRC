// Typed models for the Smart MSRTC backend responses.
//
// Field names follow the FastAPI schemas in backend/app/schemas/*.py and are
// covered by fixtures captured from the running backend (test/fixtures/backend).
// Every field the backend may omit stays nullable: the UI renders
// "Not available" instead of guessing.

String? _asString(dynamic v) => v is String ? v : null;
int? _asInt(dynamic v) => v is num ? v.toInt() : null;
double? _asDouble(dynamic v) => v is num ? v.toDouble() : null;
bool? _asBool(dynamic v) => v is bool ? v : null;

Map<String, dynamic> _map(dynamic v) =>
    v is Map<String, dynamic> ? v : <String, dynamic>{};

List<Map<String, dynamic>> _maps(dynamic v) => v is List
    ? v.whereType<Map<String, dynamic>>().toList()
    : const <Map<String, dynamic>>[];

List<String> _strings(dynamic v) =>
    v is List ? v.whereType<String>().toList() : const <String>[];

class RouteSummary {
  const RouteSummary({
    required this.routeId,
    this.routeName,
    this.originName,
    this.destinationName,
    this.originDistrict,
    this.destinationDistrict,
    this.routeType,
    this.routeDistanceKm,
    this.estimatedDuration,
    this.stopCount,
    this.verificationStatus,
    this.completenessStatus,
    this.prototypeStatus,
  });

  factory RouteSummary.fromJson(Map<String, dynamic> j) => RouteSummary(
        routeId: _asString(j['route_id']) ?? '',
        routeName: _asString(j['route_name']),
        originName: _asString(j['origin_name']),
        destinationName: _asString(j['destination_name']),
        originDistrict: _asString(j['origin_district']),
        destinationDistrict: _asString(j['destination_district']),
        routeType: _asString(j['route_type']),
        routeDistanceKm: _asDouble(j['route_distance_km']),
        estimatedDuration: _asString(j['estimated_duration']),
        stopCount: _asInt(j['stop_count']),
        verificationStatus: _asString(j['verification_status']),
        completenessStatus: _asString(j['completeness_status']),
        prototypeStatus: _asString(j['prototype_status']),
      );

  final String routeId;
  final String? routeName;
  final String? originName;
  final String? destinationName;
  final String? originDistrict;
  final String? destinationDistrict;
  final String? routeType;
  final double? routeDistanceKm;
  final String? estimatedDuration;
  final int? stopCount;
  final String? verificationStatus;
  final String? completenessStatus;
  final String? prototypeStatus;

  String get title => (routeName != null && routeName!.trim().isNotEmpty)
      ? routeName!
      : '$origin → $destination';

  String get origin => originName?.trim().isNotEmpty == true ? originName! : 'Origin not recorded';

  String get destination =>
      destinationName?.trim().isNotEmpty == true ? destinationName! : 'Destination not recorded';
}

class RouteDetail extends RouteSummary {
  const RouteDetail({
    required super.routeId,
    super.routeName,
    super.originName,
    super.destinationName,
    super.originDistrict,
    super.destinationDistrict,
    super.routeType,
    super.routeDistanceKm,
    super.estimatedDuration,
    super.stopCount,
    super.verificationStatus,
    super.completenessStatus,
    super.prototypeStatus,
    this.originStopId,
    this.destinationStopId,
    this.direction,
    this.operator,
    this.operatingStatus,
    this.districtsTraversed = const [],
    this.notes,
  });

  factory RouteDetail.fromJson(Map<String, dynamic> j) => RouteDetail(
        routeId: _asString(j['route_id']) ?? '',
        routeName: _asString(j['route_name']),
        originName: _asString(j['origin_name']),
        destinationName: _asString(j['destination_name']),
        originDistrict: _asString(j['origin_district']),
        destinationDistrict: _asString(j['destination_district']),
        routeType: _asString(j['route_type']),
        routeDistanceKm: _asDouble(j['route_distance_km']),
        estimatedDuration: _asString(j['estimated_duration']),
        stopCount: _asInt(j['stop_count']),
        verificationStatus: _asString(j['verification_status']),
        completenessStatus: _asString(j['completeness_status']),
        prototypeStatus: _asString(j['prototype_status']),
        originStopId: _asString(j['origin_stop_id']),
        destinationStopId: _asString(j['destination_stop_id']),
        direction: _asString(j['direction']),
        operator: _asString(j['operator']),
        operatingStatus: _asString(j['operating_status']),
        districtsTraversed: _strings(j['districts_traversed']),
        notes: _asString(j['notes']),
      );

  final String? originStopId;
  final String? destinationStopId;
  final String? direction;
  final String? operator;
  final String? operatingStatus;
  final List<String> districtsTraversed;
  final String? notes;
}

class RouteStopItem {
  const RouteStopItem({
    required this.stopSequence,
    required this.stopId,
    this.stopName,
    this.stopCode,
    this.district,
    this.distanceFromOriginKm,
    this.isOrigin = false,
    this.isDestination = false,
    this.boardingAllowed,
    this.alightingAllowed,
    this.coordinateStatus,
  });

  factory RouteStopItem.fromJson(Map<String, dynamic> j) => RouteStopItem(
        stopSequence: _asInt(j['stop_sequence']) ?? 0,
        stopId: _asString(j['stop_id']) ?? '',
        stopName: _asString(j['stop_name']),
        stopCode: _asString(j['stop_code']),
        district: _asString(j['district']),
        distanceFromOriginKm: _asDouble(j['distance_from_origin_km']),
        isOrigin: j['is_origin'] == true,
        isDestination: j['is_destination'] == true,
        boardingAllowed: _asBool(j['boarding_allowed']),
        alightingAllowed: _asBool(j['alighting_allowed']),
        coordinateStatus: _asString(j['coordinate_status']),
      );

  final int stopSequence;
  final String stopId;
  final String? stopName;
  final String? stopCode;
  final String? district;
  final double? distanceFromOriginKm;
  final bool isOrigin;
  final bool isDestination;
  final bool? boardingAllowed;
  final bool? alightingAllowed;
  final String? coordinateStatus;

  String get displayName =>
      stopName?.trim().isNotEmpty == true ? stopName! : 'Stop $stopSequence';
}

class StopSummary {
  const StopSummary({
    required this.stopId,
    this.name,
    this.stopType,
    this.district,
    this.cityOrTown,
    this.state,
    this.hasCoordinates = false,
    this.latitude,
    this.longitude,
    this.coordinateStatus,
    this.verificationStatus,
    this.isPassengerStop,
    this.isDepot,
  });

  factory StopSummary.fromJson(Map<String, dynamic> j) => StopSummary(
        stopId: _asString(j['stop_id']) ?? '',
        name: _asString(j['name']),
        stopType: _asString(j['stop_type']),
        district: _asString(j['district']),
        cityOrTown: _asString(j['city_or_town']),
        state: _asString(j['state']),
        hasCoordinates: j['has_coordinates'] == true,
        latitude: _asDouble(j['latitude']),
        longitude: _asDouble(j['longitude']),
        coordinateStatus: _asString(j['coordinate_status']),
        verificationStatus: _asString(j['verification_status']),
        isPassengerStop: _asBool(j['is_passenger_stop']),
        isDepot: _asBool(j['is_depot']),
      );

  final String stopId;
  final String? name;
  final String? stopType;
  final String? district;
  final String? cityOrTown;
  final String? state;
  final bool hasCoordinates;

  /// Present only when the backend holds a usable coordinate (never for
  /// quarantined or unavailable ones).
  final double? latitude;
  final double? longitude;
  final String? coordinateStatus;
  final String? verificationStatus;
  final bool? isPassengerStop;
  final bool? isDepot;

  /// Exact name used when a place is sent to the journey planner, which
  /// resolves places by name. Stops without a name are not offered for search.
  bool get hasName => name?.trim().isNotEmpty == true;

  String get displayName => hasName ? name! : stopId;
}

class StopDetail extends StopSummary {
  const StopDetail({
    required super.stopId,
    super.name,
    super.stopType,
    super.district,
    super.cityOrTown,
    super.state,
    super.hasCoordinates,
    super.latitude,
    super.longitude,
    super.coordinateStatus,
    super.verificationStatus,
    super.isPassengerStop,
    super.isDepot,
    this.nameMr,
    this.officialName,
    this.stopCode,
    this.taluka,
    this.locationConfidence,
    this.aliases = const [],
    this.notes,
  });

  factory StopDetail.fromJson(Map<String, dynamic> j) => StopDetail(
        stopId: _asString(j['stop_id']) ?? '',
        name: _asString(j['name']),
        stopType: _asString(j['stop_type']),
        district: _asString(j['district']),
        cityOrTown: _asString(j['city_or_town']),
        state: _asString(j['state']),
        hasCoordinates: j['has_coordinates'] == true,
        latitude: _asDouble(j['latitude']),
        longitude: _asDouble(j['longitude']),
        coordinateStatus: _asString(j['coordinate_status']),
        verificationStatus: _asString(j['verification_status']),
        isPassengerStop: _asBool(j['is_passenger_stop']),
        isDepot: _asBool(j['is_depot']),
        nameMr: _asString(j['name_mr']),
        officialName: _asString(j['official_name']),
        stopCode: _asString(j['stop_code']),
        taluka: _asString(j['taluka']),
        locationConfidence: _asString(j['location_confidence']),
        aliases: _strings(j['aliases']),
        notes: _asString(j['notes']),
      );

  final String? nameMr;
  final String? officialName;
  final String? stopCode;
  final String? taluka;
  final String? locationConfidence;
  final List<String> aliases;
  final String? notes;
}

/// A stop as it appears inside a journey leg.
class JourneyStop {
  const JourneyStop({
    required this.stopSequence,
    required this.stopId,
    this.stopName,
    this.district,
  });

  factory JourneyStop.fromJson(Map<String, dynamic> j) => JourneyStop(
        stopSequence: _asInt(j['stop_sequence']) ?? 0,
        stopId: _asString(j['stop_id']) ?? '',
        stopName: _asString(j['stop_name']),
        district: _asString(j['district']),
      );

  final int stopSequence;
  final String stopId;
  final String? stopName;
  final String? district;

  String get displayName =>
      stopName?.trim().isNotEmpty == true ? stopName! : stopId;
}

/// One leg of a journey: a single route travelled in stop order.
class JourneyLeg {
  const JourneyLeg({
    required this.routeId,
    required this.boardingStop,
    required this.destinationStop,
    this.routeName,
    this.routeType,
    this.boardingSequence = 0,
    this.destinationSequence = 0,
    this.intermediateStops = const [],
    this.totalStops = 0,
    this.observedServiceCount = 0,
  });

  factory JourneyLeg.fromJson(Map<String, dynamic> j) => JourneyLeg(
        routeId: _asString(j['route_id']) ?? '',
        routeName: _asString(j['route_name']),
        routeType: _asString(j['route_type']),
        boardingStop: JourneyStop.fromJson(_map(j['boarding_stop'])),
        destinationStop: JourneyStop.fromJson(_map(j['destination_stop'])),
        boardingSequence: _asInt(j['boarding_sequence']) ?? 0,
        destinationSequence: _asInt(j['destination_sequence']) ?? 0,
        intermediateStops: _maps(j['intermediate_stops']).map(JourneyStop.fromJson).toList(),
        totalStops: _asInt(j['total_stops']) ?? 0,
        observedServiceCount: _asInt(j['observed_service_count']) ?? 0,
      );

  final String routeId;
  final String? routeName;
  final String? routeType;
  final JourneyStop boardingStop;
  final JourneyStop destinationStop;
  final int boardingSequence;
  final int destinationSequence;
  final List<JourneyStop> intermediateStops;
  final int totalStops;
  final int observedServiceCount;

  String get title => routeName?.trim().isNotEmpty == true ? routeName! : routeId;
}

/// A direct journey (one leg) or a one-transfer journey (two legs).
class JourneyPlan {
  const JourneyPlan({
    required this.legCount,
    required this.legs,
    this.transferStopId,
    this.totalIntermediateStops = 0,
  });

  factory JourneyPlan.fromJson(Map<String, dynamic> j) {
    final legs = _maps(j['legs']).map(JourneyLeg.fromJson).toList();
    return JourneyPlan(
      legCount: _asInt(j['leg_count']) ?? legs.length,
      legs: legs,
      transferStopId: _asString(j['transfer_stop_id']),
      totalIntermediateStops: _asInt(j['total_intermediate_stops']) ?? 0,
    );
  }

  final int legCount;
  final List<JourneyLeg> legs;
  final String? transferStopId;
  final int totalIntermediateStops;

  bool get isDirect => legCount == 1;

  /// Stop where the passenger changes route; null for direct journeys.
  JourneyStop? get transferStop =>
      (!isDirect && legs.isNotEmpty) ? legs.first.destinationStop : null;
}

/// Response payload of `GET /journeys`.
class JourneysData {
  const JourneysData({
    required this.from,
    required this.to,
    required this.limit,
    required this.maxLegs,
    required this.resultCount,
    required this.results,
    this.note,
  });

  factory JourneysData.fromJson(Map<String, dynamic> j) => JourneysData(
        from: _asString(j['from']) ?? '',
        to: _asString(j['to']) ?? '',
        limit: _asInt(j['limit']) ?? 0,
        maxLegs: _asInt(j['max_legs']) ?? 1,
        resultCount: _asInt(j['result_count']) ?? 0,
        results: _maps(j['results']).map(JourneyPlan.fromJson).toList(),
        note: _asString(j['note']),
      );

  final String from;
  final String to;
  final int limit;
  final int maxLegs;
  final int resultCount;
  final List<JourneyPlan> results;
  final String? note;
}

/// An observed fare for one travel date. Never estimated by the backend.
class FareSummary {
  const FareSummary({
    required this.fareId,
    this.routeId,
    this.originStopId,
    this.originName,
    this.destinationStopId,
    this.destinationName,
    this.serviceCategory,
    this.busType,
    this.adultFare,
    this.currency,
    this.observationDate,
  });

  factory FareSummary.fromJson(Map<String, dynamic> j) => FareSummary(
        fareId: _asString(j['fare_id']) ?? '',
        routeId: _asString(j['route_id']),
        originStopId: _asString(j['origin_stop_id']),
        originName: _asString(j['origin_name']),
        destinationStopId: _asString(j['destination_stop_id']),
        destinationName: _asString(j['destination_name']),
        serviceCategory: _asString(j['service_category']),
        busType: _asString(j['bus_type']),
        adultFare: _asDouble(j['adult_fare']),
        currency: _asString(j['currency']),
        observationDate: _asString(j['observation_date']),
      );

  final String fareId;
  final String? routeId;
  final String? originStopId;
  final String? originName;
  final String? destinationStopId;
  final String? destinationName;
  final String? serviceCategory;
  final String? busType;
  final double? adultFare;
  final String? currency;
  final String? observationDate;

  String get adultFareLabel {
    final amount = adultFare;
    if (amount == null) return 'Fare not recorded';
    final unit = currency?.trim().isNotEmpty == true ? '${currency!.trim()} ' : '';
    return '$unit${amount.toStringAsFixed(2)}';
  }
}

/// Estimated passengers aboard one trip (backend `HeadcountPublic`).
///
/// For this milestone every record is simulated demo data (`isDemo: true`,
/// `source: dummy_provider`). The estimate is never seat availability.
class HeadcountSnapshot {
  const HeadcountSnapshot({
    required this.tripId,
    required this.passengersOnboard,
    required this.vehicleCapacity,
    required this.occupancyPercentage,
    required this.crowdingLevel,
    required this.updatedAt,
    required this.source,
    required this.isDemo,
    this.routeId,
    this.demoNote = '',
  });

  factory HeadcountSnapshot.fromJson(Map<String, dynamic> j) => HeadcountSnapshot(
        tripId: _asString(j['trip_id']) ?? '',
        routeId: _asString(j['route_id']),
        passengersOnboard: _asInt(j['passengers_onboard']) ?? 0,
        vehicleCapacity: _asInt(j['vehicle_capacity']) ?? 0,
        occupancyPercentage: _asDouble(j['occupancy_percentage']) ?? 0,
        crowdingLevel: _asString(j['crowding_level']) ?? 'unknown',
        updatedAt: _asString(j['updated_at']) ?? '',
        source: _asString(j['source']) ?? '',
        isDemo: j['is_demo'] == true,
        demoNote: _asString(j['demo_note']) ?? '',
      );

  final String tripId;
  final String? routeId;
  final int passengersOnboard;
  final int vehicleCapacity;
  final double occupancyPercentage;
  final String crowdingLevel;
  final String updatedAt;
  final String source;
  final bool isDemo;
  final String demoNote;

  String get crowdingLabel => switch (crowdingLevel) {
        'low' => 'Low',
        'moderate' => 'Moderate',
        'high' => 'High',
        _ => 'Not recorded',
      };

  /// 0..1 fraction for the occupancy bar, clamped for display.
  double get occupancyFraction =>
      vehicleCapacity > 0 ? (passengersOnboard / vehicleCapacity).clamp(0.0, 1.0) : 0;

  String get updatedDateLabel =>
      updatedAt.length >= 10 ? updatedAt.substring(0, 10) : 'Not recorded';
}

class AuthUser {
  const AuthUser({
    required this.userId,
    required this.email,
    this.fullName,
    this.phone,
    this.role,
    this.status,
  });

  factory AuthUser.fromJson(Map<String, dynamic> j) => AuthUser(
        userId: _asString(j['user_id']) ?? '',
        email: _asString(j['email']) ?? '',
        fullName: _asString(j['full_name']),
        phone: _asString(j['phone']),
        role: _asString(j['role']),
        status: _asString(j['status']),
      );

  final String userId;
  final String email;
  final String? fullName;
  final String? phone;
  final String? role;
  final String? status;

  Map<String, dynamic> toJson() => {
        'user_id': userId,
        'email': email,
        'full_name': fullName,
        'phone': phone,
        'role': role,
        'status': status,
      };
}

/// Result of `POST /auth/login`. The token is kept in secure storage only.
class AuthSession {
  const AuthSession({
    required this.accessToken,
    required this.user,
    this.tokenType,
    this.expiresIn,
    this.expiresAt,
  });

  factory AuthSession.fromJson(Map<String, dynamic> j) => AuthSession(
        accessToken: _asString(j['access_token']) ?? '',
        tokenType: _asString(j['token_type']),
        expiresIn: _asInt(j['expires_in']),
        expiresAt: _asString(j['expires_at']),
        user: AuthUser.fromJson(_map(j['user'])),
      );

  final String accessToken;
  final String? tokenType;
  final int? expiresIn;
  final String? expiresAt;
  final AuthUser user;
}

/// A ticket record. The backend never takes payment: `paymentStatus` is
/// `not_integrated` for every ticket.
class TicketRecord {
  const TicketRecord({
    required this.ticketId,
    required this.routeId,
    required this.status,
    this.originStopId,
    this.destinationStopId,
    this.tripId,
    this.fareId,
    this.adultCount = 1,
    this.totalFare,
    this.currency,
    this.paymentStatus = 'not_integrated',
    this.issuedAt,
  });

  factory TicketRecord.fromJson(Map<String, dynamic> j) => TicketRecord(
        ticketId: _asString(j['ticket_id']) ?? '',
        routeId: _asString(j['route_id']) ?? '',
        status: _asString(j['status']) ?? 'unknown',
        originStopId: _asString(j['origin_stop_id']),
        destinationStopId: _asString(j['destination_stop_id']),
        tripId: _asString(j['trip_id']),
        fareId: _asString(j['fare_id']),
        adultCount: _asInt(j['adult_count']) ?? 1,
        totalFare: _asDouble(j['total_fare']),
        currency: _asString(j['currency']),
        paymentStatus: _asString(j['payment_status']) ?? 'not_integrated',
        issuedAt: _asString(j['issued_at']),
      );

  final String ticketId;
  final String routeId;
  final String status;
  final String? originStopId;
  final String? destinationStopId;
  final String? tripId;
  final String? fareId;
  final int adultCount;
  final double? totalFare;
  final String? currency;
  final String paymentStatus;
  final String? issuedAt;

  /// Backend ticket statuses are issued, cancelled and used.
  bool get isIssued => status == 'issued';

  String get fareLabel {
    final amount = totalFare;
    if (amount == null) return 'Fare not recorded';
    final unit = currency?.trim().isNotEmpty == true ? '${currency!.trim()} ' : '';
    return '$unit${amount.toStringAsFixed(2)}';
  }
}

class DistrictSummary {
  const DistrictSummary({
    required this.districtId,
    required this.districtName,
    this.division,
    this.region,
    this.state,
    this.depotCount,
    this.stopCount,
    this.routesTraversingCount,
  });

  factory DistrictSummary.fromJson(Map<String, dynamic> j) => DistrictSummary(
        districtId: _asString(j['district_id']) ?? '',
        districtName: _asString(j['district_name']) ?? _asString(j['district_id']) ?? '',
        division: _asString(j['msrtc_division']),
        region: _asString(j['msrtc_region']),
        state: _asString(j['state']),
        depotCount: _asInt(j['depot_count']),
        stopCount: _asInt(j['stop_count']),
        routesTraversingCount: _asInt(j['routes_traversing_count']),
      );

  final String districtId;
  final String districtName;
  final String? division;
  final String? region;
  final String? state;
  final int? depotCount;
  final int? stopCount;
  final int? routesTraversingCount;
}
