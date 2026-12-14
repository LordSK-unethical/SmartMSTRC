// JSON models mirroring the FastAPI response schemas (docs/PASSENGER_API_CONTRACT.md).
// All fields that may be absent/null in the dataset stay nullable — the UI
// must render "not recorded" instead of crashing or inventing values.

int? _asInt(dynamic v) => v is num ? v.toInt() : null;
double? _asDouble(dynamic v) => v is num ? v.toDouble() : null;
String? _asString(dynamic v) => v is String ? v : null;

Map<String, dynamic> _map(dynamic v) =>
    v is Map<String, dynamic> ? v : <String, dynamic>{};

List<dynamic> _list(dynamic v) => v is List ? v : const [];

class StopSummary {
  const StopSummary({
    required this.stopId,
    this.name,
    this.stopType,
    this.district,
    this.cityOrTown,
    this.hasCoordinates = false,
    this.latitude,
    this.longitude,
    this.coordinateStatus,
  });

  factory StopSummary.fromJson(Map<String, dynamic> j) => StopSummary(
        stopId: j['stop_id'] as String,
        name: _asString(j['name']),
        stopType: _asString(j['stop_type']),
        district: _asString(j['district']),
        cityOrTown: _asString(j['city_or_town']),
        hasCoordinates: j['has_coordinates'] == true,
        latitude: _asDouble(j['latitude']),
        longitude: _asDouble(j['longitude']),
        coordinateStatus: _asString(j['coordinate_status']),
      );

  final String stopId;
  final String? name;
  final String? stopType;
  final String? district;
  final String? cityOrTown;
  final bool hasCoordinates;
  final double? latitude;
  final double? longitude;
  final String? coordinateStatus;

  String get displayName => (name != null && name!.isNotEmpty) ? name! : stopId;
}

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
    this.completenessStatus,
    this.prototypeStatus,
  });

  factory RouteSummary.fromJson(Map<String, dynamic> j) => RouteSummary(
        routeId: j['route_id'] as String,
        routeName: _asString(j['route_name']),
        originName: _asString(j['origin_name']),
        destinationName: _asString(j['destination_name']),
        originDistrict: _asString(j['origin_district']),
        destinationDistrict: _asString(j['destination_district']),
        routeType: _asString(j['route_type']),
        routeDistanceKm: _asDouble(j['route_distance_km']),
        estimatedDuration: _asString(j['estimated_duration']),
        stopCount: _asInt(j['stop_count']),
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
  final String? completenessStatus;
  final String? prototypeStatus;

  String get title => (routeName != null && routeName!.isNotEmpty)
      ? routeName!
      : '${originName ?? 'Unknown'} → ${destinationName ?? 'Unknown'}';
}

class RouteStopItem {
  const RouteStopItem({
    required this.stopSequence,
    required this.stopId,
    this.stopName,
    this.district,
    this.stopType,
    this.distanceFromOriginKm,
    this.isOrigin = false,
    this.isDestination = false,
    this.boardingAllowed,
    this.alightingAllowed,
    this.coordinateStatus,
    this.latitude,
    this.longitude,
  });

  factory RouteStopItem.fromJson(Map<String, dynamic> j) => RouteStopItem(
        stopSequence: _asInt(j['stop_sequence']) ?? 0,
        stopId: j['stop_id'] as String,
        stopName: _asString(j['stop_name']),
        district: _asString(j['district']),
        stopType: _asString(j['stop_type']),
        distanceFromOriginKm: _asDouble(j['distance_from_origin_km']),
        isOrigin: j['is_origin'] == true,
        isDestination: j['is_destination'] == true,
        boardingAllowed: j['boarding_allowed'] as bool?,
        alightingAllowed: j['alighting_allowed'] as bool?,
        coordinateStatus: _asString(j['coordinate_status']),
        latitude: _asDouble(j['latitude']),
        longitude: _asDouble(j['longitude']),
      );

  final int stopSequence;
  final String stopId;
  final String? stopName;
  final String? district;
  final String? stopType;
  final double? distanceFromOriginKm;
  final bool isOrigin;
  final bool isDestination;
  final bool? boardingAllowed;
  final bool? alightingAllowed;
  final String? coordinateStatus;
  final double? latitude;
  final double? longitude;
}

class RouteGeometry {
  const RouteGeometry({
    required this.available,
    required this.geometryClass,
    required this.officialGeometry,
    this.note,
    this.source,
    this.coordinateCount = 0,
  });

  factory RouteGeometry.fromJson(Map<String, dynamic> j) => RouteGeometry(
        available: j['available'] == true,
        geometryClass: _asString(j['geometry_class']) ?? 'unavailable',
        officialGeometry: j['official_geometry'] == true,
        note: _asString(j['note']),
        source: _asString(j['source']),
        coordinateCount: _list(j['coordinates']).length,
      );

  final bool available;
  final String geometryClass;
  final bool officialGeometry;
  final String? note;
  final String? source;
  final int coordinateCount;
}

class ServiceSummary {
  const ServiceSummary({
    required this.serviceId,
    this.routeId,
    this.serviceNo,
    this.serviceName,
    this.serviceCategory,
    this.busType,
    this.departureTime,
    this.arrivalTime,
    this.duration,
    this.operatingDays,
    this.fare,
    this.observationDate,
  });

  factory ServiceSummary.fromJson(Map<String, dynamic> j) => ServiceSummary(
        serviceId: j['service_id'] as String,
        routeId: _asString(j['route_id']),
        serviceNo: _asString(j['service_no']),
        serviceName: _asString(j['service_name']),
        serviceCategory: _asString(j['service_category']),
        busType: _asString(j['bus_type']),
        departureTime: _asString(j['departure_time']),
        arrivalTime: _asString(j['arrival_time']),
        duration: _asString(j['duration']),
        operatingDays: _asString(j['operating_days']),
        fare: _asDouble(j['fare']),
        observationDate: _asString(j['observation_date']),
      );

  final String serviceId;
  final String? routeId;
  final String? serviceNo;
  final String? serviceName;
  final String? serviceCategory;
  final String? busType;
  final String? departureTime;
  final String? arrivalTime;
  final String? duration;
  final String? operatingDays;
  final double? fare;
  final String? observationDate;

  bool get operatingDaysKnown => operatingDays != null;
}

class FareSummary {
  const FareSummary({
    required this.fareId,
    this.routeId,
    this.originName,
    this.destinationName,
    this.originStopId,
    this.destinationStopId,
    this.busType,
    this.adultFare,
    this.currency,
    this.observationDate,
  });

  factory FareSummary.fromJson(Map<String, dynamic> j) => FareSummary(
        fareId: j['fare_id'] as String,
        routeId: _asString(j['route_id']),
        originName: _asString(j['origin_name']),
        destinationName: _asString(j['destination_name']),
        originStopId: _asString(j['origin_stop_id']),
        destinationStopId: _asString(j['destination_stop_id']),
        busType: _asString(j['bus_type']),
        adultFare: _asDouble(j['adult_fare']),
        currency: _asString(j['currency']),
        observationDate: _asString(j['observation_date']),
      );

  final String fareId;
  final String? routeId;
  final String? originName;
  final String? destinationName;
  final String? originStopId;
  final String? destinationStopId;
  final String? busType;
  final double? adultFare;
  final String? currency;
  final String? observationDate;
}

class JourneyStop {
  const JourneyStop({
    required this.stopSequence,
    required this.stopId,
    this.stopName,
    this.district,
    this.latitude,
    this.longitude,
    this.coordinateStatus,
  });

  factory JourneyStop.fromJson(Map<String, dynamic> j) => JourneyStop(
        stopSequence: _asInt(j['stop_sequence']) ?? 0,
        stopId: j['stop_id'] as String,
        stopName: _asString(j['stop_name']),
        district: _asString(j['district']),
        latitude: _asDouble(j['latitude']),
        longitude: _asDouble(j['longitude']),
        coordinateStatus: _asString(j['coordinate_status']),
      );

  final int stopSequence;
  final String stopId;
  final String? stopName;
  final String? district;
  final double? latitude;
  final double? longitude;
  final String? coordinateStatus;
}

class JourneyLeg {
  const JourneyLeg({
    required this.routeId,
    this.routeName,
    required this.boardingStop,
    required this.destinationStop,
    this.intermediateStops = const [],
    this.observedServiceCount = 0,
  });

  factory JourneyLeg.fromJson(Map<String, dynamic> j) => JourneyLeg(
        routeId: j['route_id'] as String,
        routeName: _asString(j['route_name']),
        boardingStop: JourneyStop.fromJson(_map(j['boarding_stop'])),
        destinationStop: JourneyStop.fromJson(_map(j['destination_stop'])),
        intermediateStops: [
          for (final s in _list(j['intermediate_stops']))
            JourneyStop.fromJson(_map(s)),
        ],
        observedServiceCount: _asInt(j['observed_service_count']) ?? 0,
      );

  final String routeId;
  final String? routeName;
  final JourneyStop boardingStop;
  final JourneyStop destinationStop;
  final List<JourneyStop> intermediateStops;
  final int observedServiceCount;
}

class JourneyPlan {
  const JourneyPlan({
    required this.legCount,
    this.transferStopId,
    required this.legs,
  });

  factory JourneyPlan.fromJson(Map<String, dynamic> j) => JourneyPlan(
        legCount: _asInt(j['leg_count']) ?? 1,
        transferStopId: _asString(j['transfer_stop_id']),
        legs: [for (final l in _list(j['legs'])) JourneyLeg.fromJson(_map(l))],
      );

  final int legCount;
  final String? transferStopId;
  final List<JourneyLeg> legs;
}

class AppUser {
  const AppUser({
    required this.userId,
    required this.email,
    this.fullName,
    this.phone,
    this.role,
    this.status,
    this.dataSource,
  });

  factory AppUser.fromJson(Map<String, dynamic> j) => AppUser(
        userId: j['user_id'] as String,
        email: j['email'] as String,
        fullName: _asString(j['full_name']),
        phone: _asString(j['phone']),
        role: _asString(j['role']),
        status: _asString(j['status']),
        dataSource: _asString(j['data_source']),
      );

  final String userId;
  final String email;
  final String? fullName;
  final String? phone;
  final String? role;
  final String? status;
  final String? dataSource;

  Map<String, dynamic> toJson() => {
        'user_id': userId,
        'email': email,
        'full_name': fullName,
        'phone': phone,
        'role': role,
        'status': status,
        'data_source': dataSource,
      };
}

class Ticket {
  const Ticket({
    required this.ticketId,
    required this.passengerUserId,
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

  factory Ticket.fromJson(Map<String, dynamic> j) => Ticket(
        ticketId: j['ticket_id'] as String,
        passengerUserId: j['passenger_user_id'] as String,
        routeId: j['route_id'] as String,
        status: _asString(j['status']) ?? 'issued',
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
  final String passengerUserId;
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
}

class OccupancyObservation {
  const OccupancyObservation({
    required this.observationId,
    required this.tripId,
    required this.occupancyCount,
    required this.kind,
    this.recordedAt,
    this.source,
    this.boardedCount,
    this.alightedCount,
  });

  factory OccupancyObservation.fromJson(Map<String, dynamic> j) =>
      OccupancyObservation(
        observationId: j['observation_id'] as String,
        tripId: j['trip_id'] as String,
        occupancyCount: _asInt(j['occupancy_count']) ?? 0,
        kind: _asString(j['kind']) ?? 'observed',
        recordedAt: _asString(j['recorded_at']),
        source: _asString(j['source']),
        boardedCount: _asInt(j['boarded_count']),
        alightedCount: _asInt(j['alighted_count']),
      );

  final String observationId;
  final String tripId;
  final int occupancyCount;
  final String kind;
  final String? recordedAt;
  final String? source;
  final int? boardedCount;
  final int? alightedCount;
}

class StopDetail extends StopSummary {
  const StopDetail({
    required super.stopId,
    super.name,
    super.stopType,
    super.district,
    super.cityOrTown,
    super.hasCoordinates,
    super.latitude,
    super.longitude,
    super.coordinateStatus,
    this.officialName,
    this.nameEn,
    this.nameMr,
    this.stopCode,
    this.taluka,
    this.state,
    this.coordinateSource,
    this.coordinateVerificationStatus,
    this.aliases = const [],
    this.verificationStatus,
    this.notes,
  });

  factory StopDetail.fromJson(Map<String, dynamic> j) => StopDetail(
        stopId: j['stop_id'] as String,
        name: _asString(j['name']),
        stopType: _asString(j['stop_type']),
        district: _asString(j['district']),
        cityOrTown: _asString(j['city_or_town']),
        hasCoordinates: j['has_coordinates'] == true,
        latitude: _asDouble(j['latitude']),
        longitude: _asDouble(j['longitude']),
        coordinateStatus: _asString(j['coordinate_status']),
        officialName: _asString(j['official_name']),
        nameEn: _asString(j['name_en']),
        nameMr: _asString(j['name_mr']),
        stopCode: _asString(j['stop_code']),
        taluka: _asString(j['taluka']),
        state: _asString(j['state']),
        coordinateSource: _asString(j['coordinate_source']),
        coordinateVerificationStatus:
            _asString(j['coordinate_verification_status']),
        aliases: [for (final a in _list(j['aliases'])) '$a'],
        verificationStatus: _asString(j['verification_status']),
        notes: _asString(j['notes']),
      );

  final String? officialName;
  final String? nameEn;
  final String? nameMr;
  final String? stopCode;
  final String? taluka;
  final String? state;
  final String? coordinateSource;
  final String? coordinateVerificationStatus;
  final List<String> aliases;
  final String? verificationStatus;
  final String? notes;
}

Map<String, dynamic> asMap(dynamic v) => _map(v);
List<dynamic> asList(dynamic v) => _list(v);
