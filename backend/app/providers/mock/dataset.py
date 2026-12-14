"""Small, controlled mock dataset for the Smart MSRTC business APIs.

Why this exists
---------------

The PostgreSQL integration is owned by a different workstream and is not
available yet, so the business endpoints are served by an in-memory provider.

.. warning::

   **This is mock data.** It is deliberately small and hand-crafted so the API
   contract can be exercised in tests. It is **not** the production dataset and
   must never be presented as verified MSRTC information. Every record carries
   ``source_ids=("SRC_MOCK_DATASET",)`` and responses report
   ``meta.data_source = "mock"``.

The records still follow the real prototype data dictionary (status
vocabularies, field names, one-way sequencing) and deliberately include the
awkward cases the real dataset contains:

* routes with different verification / completeness / prototype states;
* a route whose ordered sequence contains the **same stop twice**;
* stops with **no** coordinates, with **provisional** coordinates and with a
  **quarantined** coordinate that must stay out of valid responses;
* routes with derived road geometry, with straight-line approximation and with
  **no** geometry at all;
* services and fares that are **single-date observations** (``operating_days``
  unknown for every service).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.models import (
    CompletenessStatus,
    CoordinateStatus,
    Currency,
    Depot,
    District,
    Division,
    Fare,
    GeometryClass,
    LocationConfidence,
    PrototypeGroup,
    PrototypeStatus,
    Route,
    RouteGeometry,
    RouteStop,
    RouteType,
    ScheduleType,
    Service,
    Stop,
    StopType,
    ValidityPeriod,
    VerificationStatus,
)

#: Provenance id stamped on every mock record so it can never be mistaken for
#: a real MSRTC source.
MOCK_SOURCE_ID = "SRC_MOCK_DATASET"

#: Observation date reused from the prototype dataset (single-date observations).
OBSERVATION_DATE = date(2026, 12, 3)


def _stop(
    stop_id: str,
    name: str,
    stop_type: StopType,
    district: str | None,
    *,
    name_mr: str | None = None,
    stop_code: str | None = None,
    taluka: str | None = None,
    city_or_town: str | None = None,
    state: str = "Maharashtra",
    latitude: float | None = None,
    longitude: float | None = None,
    coordinate_status: CoordinateStatus = CoordinateStatus.UNAVAILABLE,
    location_confidence: LocationConfidence | None = None,
    coordinate_verification_status: str | None = None,
    coordinate_accuracy: str | None = None,
    coordinate_source: str | None = None,
    verification_status: VerificationStatus | None = VerificationStatus.OFFICIAL_OBSERVED,
    is_passenger_stop: bool = True,
    is_depot: bool = False,
    aliases: tuple[str, ...] = (),
    notes: str | None = None,
) -> Stop:
    """Build a stop, enforcing that quarantined coordinates are never exposed."""
    if coordinate_status is CoordinateStatus.QUARANTINED:
        # Quarantined matches must not leak into valid location responses.
        latitude = None
        longitude = None
    elif coordinate_status is CoordinateStatus.UNAVAILABLE:
        latitude = None
        longitude = None
        location_confidence = None
    return Stop(
        stop_id=stop_id,
        official_name=name,
        name_en=name,
        name_mr=name_mr,
        stop_code=stop_code,
        stop_type=stop_type,
        district=district,
        taluka=taluka,
        city_or_town=city_or_town,
        state=state,
        latitude=latitude,
        longitude=longitude,
        coordinate_source=coordinate_source,
        coordinate_accuracy=coordinate_accuracy,
        coordinate_verification_status=coordinate_verification_status,
        coordinate_status=coordinate_status,
        location_confidence=location_confidence,
        verification_status=verification_status,
        is_passenger_stop=is_passenger_stop,
        is_depot=is_depot,
        aliases=aliases,
        source_ids=(MOCK_SOURCE_ID,),
        notes=notes,
    )


def _route(
    route_id: str,
    route_name: str,
    origin_name: str,
    destination_name: str,
    origin_stop_id: str,
    destination_stop_id: str,
    origin_district: str | None,
    destination_district: str | None,
    *,
    direction: str,
    route_type: RouteType,
    completeness_status: CompletenessStatus,
    verification_status: VerificationStatus,
    prototype_status: PrototypeStatus,
    prototype_group: PrototypeGroup,
    stop_count: int,
    route_distance_km: float | None = None,
    estimated_duration: str | None = None,
    districts_traversed: tuple[str, ...] = (),
    crosses_state_boundary: bool = False,
    origin_state: str = "Maharashtra",
    destination_state: str = "Maharashtra",
    geometry_status: str = "unavailable",
    notes: str | None = None,
) -> Route:
    return Route(
        route_id=route_id,
        route_name=route_name,
        origin_name=origin_name,
        destination_name=destination_name,
        origin_stop_id=origin_stop_id,
        destination_stop_id=destination_stop_id,
        origin_district=origin_district,
        destination_district=destination_district,
        direction=direction,
        route_type=route_type,
        route_distance_km=route_distance_km,
        estimated_duration=estimated_duration,
        stop_count=stop_count,
        operating_status="active_observed",
        operator="MSRTC",
        completeness_status=completeness_status,
        verification_status=verification_status,
        prototype_status=prototype_status,
        prototype_group=prototype_group,
        geometry_status=geometry_status,
        crosses_state_boundary=crosses_state_boundary,
        districts_traversed=districts_traversed,
        source_ids=(MOCK_SOURCE_ID,),
        notes=notes,
    )


def _depot(
    depot_id: str,
    name_en: str,
    *,
    name_mr: str | None = None,
    division: str | None = None,
    district: str | None = None,
    state: str | None = "Maharashtra",
    std_code: str | None = None,
    phone: str | None = None,
    mobile: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    coordinate_status: CoordinateStatus = CoordinateStatus.UNAVAILABLE,
    coordinate_source: str | None = None,
    coordinate_accuracy: str | None = None,
    coordinate_identity_confirmed: bool | None = None,
    osm_id: str | None = None,
    linked_stop_id: str | None = None,
    historical_stop_ids: tuple[str, ...] = (),
    verification_status: VerificationStatus | None = VerificationStatus.OFFICIAL_VERIFIED,
    manual_review: bool | None = None,
    notes: str | None = None,
) -> Depot:
    """Build a depot, enforcing coordinate honesty.

    Depot coordinates are absent in the dataset; the few provisional points are
    not identity-confirmed. Quarantined and unavailable coordinates are therefore
    stripped to ``None`` so the API can never expose a non-usable location as a
    depot's position.
    """
    if coordinate_status in (CoordinateStatus.QUARANTINED, CoordinateStatus.UNAVAILABLE):
        latitude = None
        longitude = None
    return Depot(
        depot_id=depot_id,
        depot_name_en=name_en,
        depot_name_mr=name_mr,
        division=division,
        district=district,
        state=state,
        std_code=std_code,
        phone=phone,
        mobile=mobile,
        latitude=latitude,
        longitude=longitude,
        coordinate_status=coordinate_status,
        coordinate_source=coordinate_source,
        coordinate_accuracy=coordinate_accuracy,
        coordinate_identity_confirmed=coordinate_identity_confirmed,
        osm_id=osm_id,
        linked_stop_id=linked_stop_id,
        historical_stop_ids=historical_stop_ids,
        verification_status=verification_status,
        manual_review=manual_review,
        source_ids=(MOCK_SOURCE_ID,),
        notes=notes,
    )


@dataclass(frozen=True, slots=True)
class MockDataset:
    """The in-memory dataset the mock providers read from."""

    routes: tuple[Route, ...]
    stops: tuple[Stop, ...]
    route_stops: dict[str, tuple[RouteStop, ...]]
    geometries: dict[str, RouteGeometry]
    services: tuple[Service, ...]
    fares: tuple[Fare, ...]
    depots: tuple[Depot, ...] = ()
    districts: tuple[District, ...] = ()
    divisions: tuple[Division, ...] = ()

    def stops_by_id(self) -> dict[str, Stop]:
        return {stop.stop_id: stop for stop in self.stops}


def _build_stops() -> tuple[Stop, ...]:
    return (
        _stop(
            "STOP_MOCK_PUNE_BS",
            "Pune",
            StopType.BUS_STAND,
            "Pune",
            name_mr="पुणे",
            stop_code="PUN",
            taluka="Haveli",
            city_or_town="Pune",
            latitude=18.5196,
            longitude=73.8553,
            coordinate_status=CoordinateStatus.VERIFIED,
            location_confidence=LocationConfidence.VERIFIED,
            coordinate_verification_status="verified_local_osm_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
            verification_status=VerificationStatus.OFFICIAL_VERIFIED,
            aliases=("Pune ST Stand", "Pune Bus Stand"),
        ),
        _stop(
            "STOP_MOCK_CHAKAN_BS",
            "Chakan",
            StopType.BUS_STAND,
            "Pune",
            taluka="Khed",
            city_or_town="Chakan",
        ),
        _stop(
            "STOP_MOCK_SANGAMNER_BS",
            "Sangamner",
            StopType.BUS_STAND,
            "Ahilyanagar",
            taluka="Sangamner",
            city_or_town="Sangamner",
            latitude=19.5700,
            longitude=74.2100,
            coordinate_status=CoordinateStatus.PROVISIONAL,
            location_confidence=LocationConfidence.HIGH_CONFIDENCE_CANDIDATE,
            coordinate_verification_status="osm_st_stand_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
        ),
        _stop(
            "STOP_MOCK_SINNAR_BS",
            "Sinnar",
            StopType.BUS_STAND,
            "Nashik",
            taluka="Sinnar",
            city_or_town="Sinnar",
            latitude=19.8495,
            longitude=73.9990,
            coordinate_status=CoordinateStatus.VERIFIED,
            location_confidence=LocationConfidence.VERIFIED,
            coordinate_verification_status="verified_local_osm_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
        ),
        _stop(
            "STOP_MOCK_NASHIK_ROAD_BS",
            "Nashik Road",
            StopType.BUS_STAND,
            "Nashik",
            taluka="Nashik",
            city_or_town="Nashik",
        ),
        _stop(
            "STOP_MOCK_NASHIK_BS",
            "Nashik",
            StopType.BUS_STATION,
            "Nashik",
            name_mr="नाशिक",
            stop_code="NSK",
            taluka="Nashik",
            city_or_town="Nashik",
            latitude=19.9975,
            longitude=73.7898,
            coordinate_status=CoordinateStatus.VERIFIED,
            location_confidence=LocationConfidence.VERIFIED,
            coordinate_verification_status="verified_local_osm_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
            verification_status=VerificationStatus.OFFICIAL_VERIFIED,
        ),
        _stop(
            "STOP_MOCK_HADAPSAR_STOP",
            "Hadapsar",
            StopType.BOARDING_STOP,
            "Pune",
            taluka="Haveli",
            city_or_town="Pune",
            latitude=18.5089,
            longitude=73.9260,
            coordinate_status=CoordinateStatus.PROVISIONAL,
            location_confidence=LocationConfidence.LOW_CONFIDENCE_CANDIDATE,
            coordinate_verification_status="osm_st_stand_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
        ),
        _stop(
            "STOP_MOCK_MAGARPATTA_STOP",
            "Magarpatta",
            StopType.BOARDING_STOP,
            "Pune",
            taluka="Haveli",
            city_or_town="Pune",
        ),
        _stop(
            "STOP_MOCK_PUNE_DEPOT",
            "Pune Bus Depot",
            StopType.DEPOT,
            "Pune",
            taluka="Haveli",
            city_or_town="Pune",
            verification_status=VerificationStatus.OFFICIAL_VERIFIED,
            is_passenger_stop=False,
            is_depot=True,
        ),
        _stop(
            "STOP_MOCK_MUMBAI_CENTRAL_BS",
            "Mumbai Central",
            StopType.BUS_STATION,
            "Mumbai City",
            taluka="Mumbai",
            city_or_town="Mumbai",
            latitude=18.9696,
            longitude=72.8194,
            coordinate_status=CoordinateStatus.VERIFIED,
            location_confidence=LocationConfidence.VERIFIED,
            coordinate_verification_status="verified_local_osm_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
            verification_status=VerificationStatus.OFFICIAL_VERIFIED,
        ),
        _stop(
            "STOP_MOCK_PANVEL_BS",
            "Panvel",
            StopType.BUS_STAND,
            "Raigad",
            taluka="Panvel",
            city_or_town="Panvel",
        ),
        _stop(
            "STOP_MOCK_LONAVALA_BS",
            "Lonavala",
            StopType.BUS_STAND,
            "Pune",
            taluka="Maval",
            city_or_town="Lonavala",
            latitude=18.7546,
            longitude=73.4062,
            coordinate_status=CoordinateStatus.PROVISIONAL,
            location_confidence=LocationConfidence.HIGH_CONFIDENCE_CANDIDATE,
            coordinate_verification_status="osm_st_stand_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
        ),
        _stop(
            "STOP_MOCK_TALEGAON_BS",
            "Talegaon",
            StopType.BUS_STAND,
            "Pune",
            taluka="Maval",
            city_or_town="Talegaon",
            # A candidate coordinate exists but is geometrically inconsistent
            # with the stop's district: quarantined, and therefore excluded.
            coordinate_status=CoordinateStatus.QUARANTINED,
            location_confidence=LocationConfidence.QUARANTINED,
            verification_status=VerificationStatus.UNVERIFIED,
            notes="Mock: candidate coordinate quarantined (district mismatch). Do NOT use.",
        ),
        _stop("STOP_MOCK_KOLHAPUR_BS", "Kolhapur", StopType.BUS_STAND, "Kolhapur"),
        _stop(
            "STOP_MOCK_SATARA_BS",
            "Satara",
            StopType.BUS_STAND,
            "Satara",
            latitude=17.6805,
            longitude=74.0183,
            coordinate_status=CoordinateStatus.VERIFIED,
            location_confidence=LocationConfidence.VERIFIED,
            coordinate_verification_status="verified_local_osm_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
        ),
        _stop("STOP_MOCK_SOLAPUR_BS", "Solapur", StopType.BUS_STAND, "Solapur"),
        _stop(
            "STOP_MOCK_NAGPUR_BS",
            "Nagpur",
            StopType.BUS_STATION,
            "Nagpur",
            latitude=21.1458,
            longitude=79.0882,
            coordinate_status=CoordinateStatus.VERIFIED,
            location_confidence=LocationConfidence.VERIFIED,
            coordinate_verification_status="verified_local_osm_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
            verification_status=VerificationStatus.OFFICIAL_VERIFIED,
        ),
        _stop(
            "STOP_MOCK_AMRAVATI_BS",
            "Amravati",
            StopType.BUS_STAND,
            "Amravati",
            latitude=20.9374,
            longitude=77.7796,
            coordinate_status=CoordinateStatus.PROVISIONAL,
            location_confidence=LocationConfidence.HIGH_CONFIDENCE_CANDIDATE,
            coordinate_verification_status="osm_st_stand_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
        ),
        _stop(
            "STOP_MOCK_THANE_BS",
            "Thane",
            StopType.BUS_STAND,
            "Thane",
            latitude=19.2183,
            longitude=72.9781,
            coordinate_status=CoordinateStatus.VERIFIED,
            location_confidence=LocationConfidence.VERIFIED,
            coordinate_verification_status="verified_local_osm_name_match",
            coordinate_accuracy="osm_derived",
            coordinate_source="SRC_OSM_OVERPASS_SEED",
        ),
        _stop("STOP_MOCK_DOMBIVLI_BS", "Dombivli", StopType.BUS_STAND, "Thane"),
        _stop(
            "STOP_MOCK_HYDERABAD_BS",
            "Hyderabad",
            StopType.BUS_STATION,
            "Hyderabad",
            city_or_town="Hyderabad",
            state="Telangana",
            verification_status=VerificationStatus.THIRD_PARTY_VERIFIED,
        ),
        _stop("STOP_MOCK_TARAKPUR_BS", "TARAKPUR", StopType.BUS_STAND, "Ahilyanagar"),
        _stop("STOP_MOCK_RAHURI_BS", "RAHURI", StopType.BUS_STAND, "Ahilyanagar"),
        _stop(
            "STOP_MOCK_CHINCHOLI_FATA_STOP",
            "CHINCHOLI FATA",
            StopType.BOARDING_STOP,
            "Ahilyanagar",
        ),
    )


def _build_routes() -> tuple[Route, ...]:
    return (
        _route(
            "RTE_MOCK_PUNE_NASHIK_01",
            "Pune to Nashik via Chakan",
            "Pune",
            "Nashik",
            "STOP_MOCK_PUNE_BS",
            "STOP_MOCK_NASHIK_BS",
            "Pune",
            "Nashik",
            direction="PUNE -> NASHIK",
            route_type=RouteType.INTERDISTRICT,
            completeness_status=CompletenessStatus.COMPLETE_VERIFIED,
            verification_status=VerificationStatus.OFFICIAL_OBSERVED,
            prototype_status=PrototypeStatus.VERIFIED,
            prototype_group=PrototypeGroup.A_PROTOTYPE_READY,
            stop_count=6,
            route_distance_km=210.5,
            estimated_duration="05:30",
            districts_traversed=("Pune", "Ahilyanagar", "Nashik"),
            notes="Mock: complete ordered sequence with derived road geometry.",
        ),
        _route(
            "RTE_MOCK_NASHIK_PUNE_02",
            "Nashik to Pune via Sinnar",
            "Nashik",
            "Pune",
            "STOP_MOCK_NASHIK_BS",
            "STOP_MOCK_PUNE_BS",
            "Nashik",
            "Pune",
            direction="NASHIK -> PUNE",
            route_type=RouteType.INTERDISTRICT,
            completeness_status=CompletenessStatus.COMPLETE_VERIFIED,
            verification_status=VerificationStatus.OFFICIAL_OBSERVED,
            prototype_status=PrototypeStatus.VERIFIED,
            prototype_group=PrototypeGroup.A_PROTOTYPE_READY,
            stop_count=6,
            route_distance_km=210.5,
            estimated_duration="05:31",
            districts_traversed=("Nashik", "Ahilyanagar", "Pune"),
            notes="Mock: the explicit reverse of RTE_MOCK_PUNE_NASHIK_01.",
        ),
        _route(
            "RTE_MOCK_PUNE_LOOP_03",
            "Pune City Loop",
            "Pune",
            "Pune",
            "STOP_MOCK_PUNE_BS",
            "STOP_MOCK_PUNE_BS",
            "Pune",
            "Pune",
            direction="PUNE -> PUNE",
            route_type=RouteType.INTRADISTRICT,
            completeness_status=CompletenessStatus.COMPLETE_VERIFIED,
            verification_status=VerificationStatus.THIRD_PARTY_VERIFIED,
            prototype_status=PrototypeStatus.SOURCED_UNVERIFIED,
            prototype_group=PrototypeGroup.A_PROTOTYPE_READY,
            stop_count=5,
            route_distance_km=22.0,
            estimated_duration="01:00",
            districts_traversed=("Pune",),
            notes="Mock: town-loop sequence that revisits the same stops.",
        ),
        _route(
            "RTE_MOCK_MUMBAI_PUNE_04",
            "Mumbai to Pune via Expressway",
            "Mumbai Central",
            "Pune",
            "STOP_MOCK_MUMBAI_CENTRAL_BS",
            "STOP_MOCK_PUNE_BS",
            "Mumbai City",
            "Pune",
            direction="MUMBAI CENTRAL -> PUNE",
            route_type=RouteType.INTERDISTRICT,
            completeness_status=CompletenessStatus.PARTIAL_VERIFIED,
            verification_status=VerificationStatus.OFFICIAL_OBSERVED,
            prototype_status=PrototypeStatus.SOURCED_UNVERIFIED,
            prototype_group=PrototypeGroup.B_INCOMPLETE_STATEWIDE,
            stop_count=5,
            route_distance_km=148.6,
            estimated_duration="03:15",
            districts_traversed=("Mumbai City", "Raigad", "Pune"),
            notes="Mock: straight-line approximation; includes a quarantined stop.",
        ),
        _route(
            "RTE_MOCK_KOLHAPUR_SATARA_05",
            "Kolhapur to Satara",
            "Kolhapur",
            "Satara",
            "STOP_MOCK_KOLHAPUR_BS",
            "STOP_MOCK_SATARA_BS",
            "Kolhapur",
            "Satara",
            direction="KOLHAPUR -> SATARA",
            route_type=RouteType.INTRADISTRICT,
            completeness_status=CompletenessStatus.ENDPOINT_ONLY,
            verification_status=VerificationStatus.UNVERIFIED,
            prototype_status=PrototypeStatus.NEEDS_REVIEW,
            prototype_group=PrototypeGroup.B_INCOMPLETE_STATEWIDE,
            stop_count=2,
            notes="Mock: only origin and destination are known; no geometry.",
        ),
        _route(
            "RTE_MOCK_PUNE_SOLAPUR_06",
            "Pune to Solapur",
            "Pune",
            "Solapur",
            "STOP_MOCK_PUNE_BS",
            "STOP_MOCK_SOLAPUR_BS",
            "Pune",
            "Solapur",
            direction="PUNE -> SOLAPUR",
            route_type=RouteType.CANDIDATE_THIRD_PARTY,
            completeness_status=CompletenessStatus.CANDIDATE_UNVERIFIED,
            verification_status=VerificationStatus.THIRD_PARTY_VERIFIED,
            prototype_status=PrototypeStatus.UNRESOLVED,
            prototype_group=PrototypeGroup.B_INCOMPLETE_STATEWIDE,
            stop_count=2,
            notes="Mock: third-party listing without official confirmation.",
        ),
        _route(
            "RTE_MOCK_NAGPUR_AMRAVATI_07",
            "Nagpur to Amravati Express",
            "Nagpur",
            "Amravati",
            "STOP_MOCK_NAGPUR_BS",
            "STOP_MOCK_AMRAVATI_BS",
            "Nagpur",
            "Amravati",
            direction="NAGPUR -> AMRAVATI",
            route_type=RouteType.AC_EXPRESS,
            completeness_status=CompletenessStatus.COMPLETE_VERIFIED,
            verification_status=VerificationStatus.OFFICIAL_VERIFIED,
            prototype_status=PrototypeStatus.VERIFIED,
            prototype_group=PrototypeGroup.A_PROTOTYPE_READY,
            stop_count=2,
            route_distance_km=152.0,
            estimated_duration="02:45",
            districts_traversed=("Nagpur", "Amravati"),
        ),
        _route(
            "RTE_MOCK_THANE_MUMBAI_08",
            "Thane to Mumbai Central",
            "Thane",
            "Mumbai Central",
            "STOP_MOCK_THANE_BS",
            "STOP_MOCK_MUMBAI_CENTRAL_BS",
            "Thane",
            "Mumbai City",
            direction="THANE -> MUMBAI CENTRAL",
            route_type=RouteType.INTRADISTRICT,
            completeness_status=CompletenessStatus.PARTIAL_VERIFIED,
            verification_status=VerificationStatus.OFFICIAL_OBSERVED,
            prototype_status=PrototypeStatus.SOURCED_UNVERIFIED,
            prototype_group=PrototypeGroup.B_INCOMPLETE_STATEWIDE,
            stop_count=3,
            route_distance_km=42.0,
            districts_traversed=("Thane", "Mumbai Suburban", "Mumbai City"),
        ),
        _route(
            "RTE_MOCK_PUNE_HYDERABAD_09",
            "Pune to Hyderabad",
            "Pune",
            "Hyderabad",
            "STOP_MOCK_PUNE_BS",
            "STOP_MOCK_HYDERABAD_BS",
            "Pune",
            "Hyderabad",
            direction="PUNE -> HYDERABAD",
            route_type=RouteType.INTERSTATE,
            completeness_status=CompletenessStatus.CANDIDATE_UNVERIFIED,
            verification_status=VerificationStatus.UNVERIFIED,
            prototype_status=PrototypeStatus.UNRESOLVED,
            prototype_group=PrototypeGroup.B_INCOMPLETE_STATEWIDE,
            stop_count=3,
            crosses_state_boundary=True,
            destination_state="Telangana",
            districts_traversed=("Pune", "Solapur"),
            notes="Mock: interstate candidate crossing the state boundary.",
        ),
        _route(
            "RTE_MOCK_TARAKPUR_SANGAMNER_10",
            "PARNER TO NASIK MAHAMARG VIA JAMGAON",
            "TARAKPUR",
            "SANGAMNER",
            "STOP_MOCK_TARAKPUR_BS",
            "STOP_MOCK_SANGAMNER_BS",
            "Ahilyanagar",
            "Nashik",
            direction="TARAKPUR -> SANGAMNER",
            route_type=RouteType.INTERDISTRICT,
            completeness_status=CompletenessStatus.PARTIAL_VERIFIED,
            verification_status=VerificationStatus.THIRD_PARTY_VERIFIED,
            prototype_status=PrototypeStatus.SOURCED_UNVERIFIED,
            prototype_group=PrototypeGroup.B_INCOMPLETE_STATEWIDE,
            stop_count=4,
            route_distance_km=208.2,
            estimated_duration="02:37",
            districts_traversed=("Ahilyanagar", "Nashik"),
            notes="Mock: straight-line approximation; sourced but not complete.",
        ),
    )


def _build_route_stops(stops_by_id: dict[str, Stop]) -> dict[str, tuple[RouteStop, ...]]:
    def rs(
        sequence: int,
        stop_id: str,
        *,
        stage: int | None = None,
        distance: float | None = None,
        arrival: str | None = None,
        departure: str | None = None,
        is_origin: bool = False,
        is_destination: bool = False,
        verification_status: str = "official_observed",
    ) -> RouteStop:
        stop = stops_by_id[stop_id]
        return RouteStop(
            stop_sequence=sequence,
            stop_id=stop_id,
            stop_name=stop.name_en,
            stop_code=stop.stop_code,
            stage_no=stage,
            district=stop.district,
            distance_from_origin_km=distance,
            arrival_time_offset=arrival,
            departure_time_offset=departure,
            boarding_allowed=True,
            alighting_allowed=True,
            is_origin=is_origin,
            is_destination=is_destination,
            verification_status=verification_status,
            stop_type=stop.stop_type,
            latitude=stop.latitude,
            longitude=stop.longitude,
            coordinate_status=stop.coordinate_status,
            coordinate_verification_status=stop.coordinate_verification_status,
        )

    return {
        "RTE_MOCK_PUNE_NASHIK_01": (
            rs(1, "STOP_MOCK_PUNE_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_CHAKAN_BS", stage=2, distance=32.4),
            rs(3, "STOP_MOCK_SANGAMNER_BS", stage=3, distance=105.8),
            rs(4, "STOP_MOCK_SINNAR_BS", stage=4, distance=145.2),
            rs(5, "STOP_MOCK_NASHIK_ROAD_BS", stage=5, distance=190.0),
            rs(6, "STOP_MOCK_NASHIK_BS", stage=6, distance=210.5, is_destination=True),
        ),
        "RTE_MOCK_NASHIK_PUNE_02": (
            rs(1, "STOP_MOCK_NASHIK_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_NASHIK_ROAD_BS", stage=2, distance=20.5),
            rs(3, "STOP_MOCK_SINNAR_BS", stage=3, distance=65.3),
            rs(4, "STOP_MOCK_SANGAMNER_BS", stage=4, distance=104.7),
            rs(5, "STOP_MOCK_CHAKAN_BS", stage=5, distance=178.1),
            rs(6, "STOP_MOCK_PUNE_BS", stage=6, distance=210.5, is_destination=True),
        ),
        # Town loop: Hadapsar and Pune legitimately appear more than once.
        "RTE_MOCK_PUNE_LOOP_03": (
            rs(1, "STOP_MOCK_PUNE_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_HADAPSAR_STOP", stage=2, distance=9.5),
            rs(3, "STOP_MOCK_MAGARPATTA_STOP", stage=3, distance=13.2),
            rs(4, "STOP_MOCK_HADAPSAR_STOP", stage=4, distance=18.6),
            rs(5, "STOP_MOCK_PUNE_BS", stage=5, distance=22.0, is_destination=True),
        ),
        "RTE_MOCK_MUMBAI_PUNE_04": (
            rs(1, "STOP_MOCK_MUMBAI_CENTRAL_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_PANVEL_BS", stage=2, distance=38.0),
            rs(3, "STOP_MOCK_LONAVALA_BS", stage=3, distance=94.0),
            rs(4, "STOP_MOCK_TALEGAON_BS", stage=4, distance=120.0),
            rs(5, "STOP_MOCK_PUNE_BS", stage=5, distance=148.6, is_destination=True),
        ),
        "RTE_MOCK_KOLHAPUR_SATARA_05": (
            rs(1, "STOP_MOCK_KOLHAPUR_BS", stage=1, distance=0.0, is_origin=True),
            rs(
                2,
                "STOP_MOCK_SATARA_BS",
                stage=2,
                distance=120.0,
                is_destination=True,
                verification_status="unverified",
            ),
        ),
        "RTE_MOCK_PUNE_SOLAPUR_06": (
            rs(1, "STOP_MOCK_PUNE_BS", stage=1, distance=0.0, is_origin=True),
            rs(
                2,
                "STOP_MOCK_SOLAPUR_BS",
                stage=2,
                distance=250.0,
                is_destination=True,
                verification_status="third_party_verified",
            ),
        ),
        "RTE_MOCK_NAGPUR_AMRAVATI_07": (
            rs(1, "STOP_MOCK_NAGPUR_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_AMRAVATI_BS", stage=2, distance=152.0, is_destination=True),
        ),
        "RTE_MOCK_THANE_MUMBAI_08": (
            rs(1, "STOP_MOCK_THANE_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_DOMBIVLI_BS", stage=2, distance=13.0),
            rs(3, "STOP_MOCK_MUMBAI_CENTRAL_BS", stage=3, distance=42.0, is_destination=True),
        ),
        "RTE_MOCK_PUNE_HYDERABAD_09": (
            rs(1, "STOP_MOCK_PUNE_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_SOLAPUR_BS", stage=2, distance=250.0),
            rs(
                3,
                "STOP_MOCK_HYDERABAD_BS",
                stage=3,
                distance=560.0,
                is_destination=True,
                verification_status="unverified",
            ),
        ),
        "RTE_MOCK_TARAKPUR_SANGAMNER_10": (
            rs(1, "STOP_MOCK_TARAKPUR_BS", stage=1, distance=0.0, is_origin=True),
            rs(2, "STOP_MOCK_RAHURI_BS", stage=2, distance=45.0),
            rs(3, "STOP_MOCK_CHINCHOLI_FATA_STOP", stage=3, distance=96.0),
            rs(4, "STOP_MOCK_SANGAMNER_BS", stage=4, distance=208.2, is_destination=True),
        ),
    }


def _geometry(
    route_id: str,
    geometry_class: GeometryClass,
    coordinates: tuple[tuple[float, float], ...],
    *,
    source: str | None,
    note: str | None,
    geolocated_stops_used: int | None = None,
    total_stops: int | None = None,
) -> RouteGeometry:
    return RouteGeometry(
        route_id=route_id,
        available=True,
        geometry_class=geometry_class,
        official_geometry=False,
        geometry_type="LineString",
        coordinates=coordinates,
        source=source,
        note=note,
        geolocated_stops_used=geolocated_stops_used,
        total_stops=total_stops,
        derived_at="2026-12-02",
    )


def _unavailable_geometry(route_id: str) -> RouteGeometry:
    return RouteGeometry(
        route_id=route_id,
        available=False,
        geometry_class=GeometryClass.UNAVAILABLE,
        official_geometry=False,
        geometry_type=None,
        coordinates=(),
        note="No geometry is available for this route in the dataset.",
    )


def _build_geometries() -> dict[str, RouteGeometry]:
    return {
        # Derived road-network geometry (OSRM) — never official, never precise.
        "RTE_MOCK_PUNE_NASHIK_01": _geometry(
            "RTE_MOCK_PUNE_NASHIK_01",
            GeometryClass.ROUTE_DERIVED_ROAD_NETWORK_OSRM,
            (
                (73.8553, 18.5196),
                (73.8630, 18.7600),
                (74.2100, 19.5700),
                (73.9990, 19.8495),
                (73.7898, 19.9975),
            ),
            source="OSRM",
            note=(
                "Derived from OSRM road network between geolocated stops. "
                "NOT official MSRTC geometry and NOT a survey."
            ),
            geolocated_stops_used=5,
            total_stops=6,
        ),
        "RTE_MOCK_PUNE_LOOP_03": _geometry(
            "RTE_MOCK_PUNE_LOOP_03",
            GeometryClass.ROUTE_STRAIGHT_LINE_APPROXIMATION,
            ((73.8553, 18.5196), (73.9260, 18.5089), (73.8553, 18.5196)),
            source=None,
            note=(
                "Straight-line approximation between geolocated stops. "
                "Does NOT follow roads and is not a real road alignment."
            ),
            geolocated_stops_used=2,
            total_stops=5,
        ),
        "RTE_MOCK_MUMBAI_PUNE_04": _geometry(
            "RTE_MOCK_MUMBAI_PUNE_04",
            GeometryClass.ROUTE_STRAIGHT_LINE_APPROXIMATION,
            ((72.8194, 18.9696), (73.4062, 18.7546), (73.8553, 18.5196)),
            source=None,
            note=(
                "Straight-line approximation between geolocated stops. "
                "Does NOT follow roads and is not a real road alignment."
            ),
            geolocated_stops_used=3,
            total_stops=5,
        ),
        "RTE_MOCK_TARAKPUR_SANGAMNER_10": _geometry(
            "RTE_MOCK_TARAKPUR_SANGAMNER_10",
            GeometryClass.ROUTE_STRAIGHT_LINE_APPROXIMATION,
            ((74.2100, 19.5700), (74.7403, 19.1066)),
            source=None,
            note=(
                "Straight-line approximation between geolocated stops. "
                "Does NOT follow roads and is not a real road alignment."
            ),
            geolocated_stops_used=1,
            total_stops=4,
        ),
    }


def _build_services() -> tuple[Service, ...]:
    def svc(
        service_id: str,
        route_id: str,
        service_no: str,
        service_name: str,
        departure_stop_id: str,
        departure_time: str,
        arrival_stop_id: str,
        arrival_time: str,
        duration: str,
        fare: float,
        *,
        service_category: str = "ORDINARY",
        bus_type: str = "ORDINARY",
        service_status: str = "observed_available",
        verification_status: VerificationStatus = VerificationStatus.OFFICIAL_OBSERVED,
    ) -> Service:
        return Service(
            service_id=service_id,
            route_id=route_id,
            service_no=service_no,
            service_name=service_name,
            service_category=service_category,
            bus_type=bus_type,
            departure_stop_id=departure_stop_id,
            departure_time=departure_time,
            arrival_stop_id=arrival_stop_id,
            arrival_time=arrival_time,
            duration=duration,
            # Unknown in the dataset for every row — never assumed to be "daily".
            operating_days=None,
            schedule_type=ScheduleType.DATE_SPECIFIC_OBSERVED,
            service_status=service_status,
            currency=Currency.INR,
            fare=fare,
            observation_date=OBSERVATION_DATE,
            verification_status=verification_status,
            source_id=MOCK_SOURCE_ID,
            notes=(
                "Mock: observed for travel date 2026-12-03 only; not established "
                "as a recurring schedule."
            ),
        )

    return (
        svc(
            "SRV_MOCK_PUNE_NASHIK_0600",
            "RTE_MOCK_PUNE_NASHIK_01",
            "M13311/1",
            "PUNE TO NASHIK VIA CHAKAN",
            "STOP_MOCK_PUNE_BS",
            "06:00",
            "STOP_MOCK_NASHIK_BS",
            "11:30",
            "05:30",
            315.0,
            service_category="RAJMATA JIJAU",
            bus_type="RAJMATA JIJAU",
        ),
        svc(
            "SRV_MOCK_PUNE_NASHIK_1730",
            "RTE_MOCK_PUNE_NASHIK_01",
            "M13311/2",
            "PUNE TO NASHIK VIA CHAKAN (EVENING)",
            "STOP_MOCK_PUNE_BS",
            "17:30",
            "STOP_MOCK_NASHIK_BS",
            "23:00",
            "05:30",
            315.0,
        ),
        svc(
            "SRV_MOCK_NASHIK_PUNE_0630",
            "RTE_MOCK_NASHIK_PUNE_02",
            "M13312/1",
            "NASHIK TO PUNE VIA SINNAR",
            "STOP_MOCK_NASHIK_BS",
            "06:30",
            "STOP_MOCK_PUNE_BS",
            "12:00",
            "05:30",
            315.0,
        ),
        svc(
            "SRV_MOCK_PUNE_LOOP_0900",
            "RTE_MOCK_PUNE_LOOP_03",
            "L0042/1",
            "PUNE CITY LOOP",
            "STOP_MOCK_PUNE_BS",
            "09:00",
            "STOP_MOCK_PUNE_BS",
            "10:00",
            "01:00",
            25.0,
        ),
        svc(
            "SRV_MOCK_MUMBAI_PUNE_0700",
            "RTE_MOCK_MUMBAI_PUNE_04",
            "M22010/1",
            "MUMBAI TO PUNE VIA EXPRESSWAY",
            "STOP_MOCK_MUMBAI_CENTRAL_BS",
            "07:00",
            "STOP_MOCK_PUNE_BS",
            "10:15",
            "03:15",
            320.0,
            service_category="SHIVNERI",
            bus_type="SHIVNERI",
        ),
        svc(
            "SRV_MOCK_TARAKPUR_SANGAMNER_0700",
            "RTE_MOCK_TARAKPUR_SANGAMNER_10",
            "M10022/1",
            "TARAKPUR TO SANGAMNER VIA JAMGAON",
            "STOP_MOCK_TARAKPUR_BS",
            "07:00",
            "STOP_MOCK_SANGAMNER_BS",
            "09:37",
            "02:37",
            85.0,
            verification_status=VerificationStatus.THIRD_PARTY_VERIFIED,
        ),
    )


def _build_fares() -> tuple[Fare, ...]:
    def fare(
        fare_id: str,
        route_id: str,
        origin_stop_id: str,
        origin_name: str,
        destination_stop_id: str,
        destination_name: str,
        adult_fare: float,
        *,
        service_category: str = "ORDINARY",
        bus_type: str = "ORDINARY",
        verification_status: VerificationStatus = VerificationStatus.OFFICIAL_OBSERVED,
    ) -> Fare:
        return Fare(
            fare_id=fare_id,
            route_id=route_id,
            origin_stop_id=origin_stop_id,
            origin_name=origin_name,
            destination_stop_id=destination_stop_id,
            destination_name=destination_name,
            service_category=service_category,
            bus_type=bus_type,
            adult_fare=adult_fare,
            # Child fare, reservation charges and surcharges are null in the
            # dataset — kept null here too rather than invented.
            child_fare=None,
            concession_category="standard_adult",
            currency=Currency.INR,
            observation_date=OBSERVATION_DATE,
            validity_period=ValidityPeriod.DATE_SPECIFIC_OBSERVATION,
            verification_status=verification_status,
            source_id=MOCK_SOURCE_ID,
            notes="Mock: adult fare observed for 2026-12-03 only.",
        )

    return (
        fare(
            "FARE_MOCK_PUNE_NASHIK",
            "RTE_MOCK_PUNE_NASHIK_01",
            "STOP_MOCK_PUNE_BS",
            "Pune",
            "STOP_MOCK_NASHIK_BS",
            "Nashik",
            315.0,
            service_category="RAJMATA JIJAU",
            bus_type="RAJMATA JIJAU",
        ),
        fare(
            "FARE_MOCK_NASHIK_PUNE",
            "RTE_MOCK_NASHIK_PUNE_02",
            "STOP_MOCK_NASHIK_BS",
            "Nashik",
            "STOP_MOCK_PUNE_BS",
            "Pune",
            315.0,
        ),
        fare(
            "FARE_MOCK_PUNE_HADAPSAR",
            "RTE_MOCK_PUNE_LOOP_03",
            "STOP_MOCK_PUNE_BS",
            "Pune",
            "STOP_MOCK_HADAPSAR_STOP",
            "Hadapsar",
            25.0,
        ),
        fare(
            "FARE_MOCK_MUMBAI_PUNE",
            "RTE_MOCK_MUMBAI_PUNE_04",
            "STOP_MOCK_MUMBAI_CENTRAL_BS",
            "Mumbai Central",
            "STOP_MOCK_PUNE_BS",
            "Pune",
            320.0,
            service_category="SHIVNERI",
            bus_type="SHIVNERI",
        ),
        fare(
            "FARE_MOCK_TARAKPUR_SANGAMNER",
            "RTE_MOCK_TARAKPUR_SANGAMNER_10",
            "STOP_MOCK_TARAKPUR_BS",
            "TARAKPUR",
            "STOP_MOCK_SANGAMNER_BS",
            "SANGAMNER",
            85.0,
            verification_status=VerificationStatus.THIRD_PARTY_VERIFIED,
        ),
    )


def _build_depots() -> tuple[Depot, ...]:
    return (
        _depot(
            "DEPOT_MOCK_PUNE_SWARGATE",
            "Swargate Depot",
            division="Pune",
            district="Pune",
            std_code="020",
            phone="24442968",
            linked_stop_id="STOP_MOCK_PUNE_DEPOT",
            historical_stop_ids=("STOP_MOCK_PUNE_DEPOT",),
            manual_review=True,
            notes=(
                "Mock: coordinates removed during a data audit; identity of the "
                "depot location was not established."
            ),
        ),
        _depot(
            "DEPOT_MOCK_PUNE_SHIVAJINAGAR",
            "Shivajinagar Depot",
            name_mr="शिवाजीनगर",
            division="Pune",
            district="Pune",
            std_code="020",
            phone="25827551",
            latitude=18.5308,
            longitude=73.8478,
            coordinate_status=CoordinateStatus.PROVISIONAL,
            coordinate_source="SRC_OSM_OVERPASS_SEED",
            coordinate_accuracy="osm_derived",
            coordinate_identity_confirmed=False,
            osm_id="node/mock-1",
            linked_stop_id="STOP_MOCK_PUNE_DEPOT",
            historical_stop_ids=("STOP_MOCK_PUNE_DEPOT",),
            manual_review=False,
            notes=(
                "Mock: provisional candidate point only. The depot identity is NOT "
                "confirmed against OSM; the coordinate must not be treated as verified."
            ),
        ),
        _depot(
            "DEPOT_MOCK_PUNE_BHOR",
            "Bhor Depot",
            name_mr="भोर",
            division="Pune",
            district="Pune",
            std_code="02123",
            phone="222607",
            linked_stop_id="STOP_MOCK_PUNE_DEPOT",
            manual_review=True,
        ),
        _depot(
            "DEPOT_MOCK_NASHIK_CBS",
            "Nashik CBS Depot",
            division="Nashik",
            district="Nashik",
            std_code="0253",
            phone="2309111",
            linked_stop_id="STOP_MOCK_NASHIK_BS",
            historical_stop_ids=("STOP_MOCK_NASHIK_BS",),
        ),
        _depot(
            "DEPOT_MOCK_SANGAMNER",
            "Sangamner Depot",
            division="Ahilyanagar",
            district="Ahilyanagar",
            std_code="02425",
            phone="222210",
            linked_stop_id="STOP_MOCK_SANGAMNER_BS",
        ),
        _depot(
            "DEPOT_MOCK_MUMBAI_CENTRAL",
            "Mumbai Central Depot",
            division="Mumbai",
            district="Mumbai City",
            std_code="022",
            phone="23070201",
            linked_stop_id="STOP_MOCK_MUMBAI_CENTRAL_BS",
        ),
        _depot(
            "DEPOT_MOCK_KOLHAPUR",
            "Kolhapur Depot",
            division="Kolhapur",
            district="Kolhapur",
            std_code="0231",
            phone="2656677",
            # A candidate point existed but is geometrically inconsistent with the
            # depot's district: quarantined and therefore never exposed.
            coordinate_status=CoordinateStatus.QUARANTINED,
            verification_status=VerificationStatus.UNVERIFIED,
            manual_review=True,
            notes="Mock: candidate coordinate quarantined. Do NOT use as a location.",
        ),
        _depot(
            "DEPOT_MOCK_AMRAVATI",
            "Amravati Depot",
            division="Amravati",
            district="Amravati",
            std_code="0721",
            phone="2553344",
            linked_stop_id="STOP_MOCK_AMRAVATI_BS",
        ),
        _depot(
            "DEPOT_MOCK_DIVISION_ONLY",
            "Division-only Depot",
            division="Pune",
            district=None,
            manual_review=True,
            notes=(
                "Mock: district association is not recorded for this depot, so it is "
                "reported as null rather than guessed from its name."
            ),
        ),
    )


def _slug(value: str) -> str:
    """Return an upper-case, identifier-safe slug derived from a name."""
    cleaned = [ch if ch.isalnum() else "_" for ch in value.upper()]
    return "".join(cleaned).strip("_")


def _same_name(value: str | None, name: str) -> bool:
    return value is not None and value.casefold() == name.casefold()


#: District roster shared by the mock dataset, with the metadata the dataset
#: records for each district. ``(name, msrtc_division, msrtc_region, historical)``.
_DISTRICT_DEFS: tuple[tuple[str, str, str, tuple[str, ...]], ...] = (
    ("Pune", "Pune", "Nashik", ("Poona",)),
    ("Ahilyanagar", "Ahilyanagar", "Nashik", ("Ahmednagar", "Ahilya Nagar")),
    ("Nashik", "Nashik", "Nashik", ("Nasik",)),
    ("Mumbai City", "Mumbai", "Mumbai", ()),
    ("Mumbai Suburban", "Mumbai", "Mumbai", ()),
    ("Raigad", "Mumbai", "Mumbai", ("Kolaba",)),
    ("Thane", "Mumbai", "Mumbai", ()),
    ("Kolhapur", "Kolhapur", "Pune", ()),
    ("Satara", "Satara", "Pune", ()),
    ("Solapur", "Solapur", "Pune", ("Sholapur",)),
    ("Nagpur", "Nagpur", "Nagpur", ()),
    ("Amravati", "Amravati", "Amravati", ()),
    # Division is deliberately NOT the same as the district name here, mirroring
    # the real dataset where a division may cover a differently-named district.
    ("Gondia", "Bhandara", "Nagpur", ("Gondiya",)),
)


def _build_districts(
    stops: tuple[Stop, ...],
    routes: tuple[Route, ...],
    depots: tuple[Depot, ...],
) -> tuple[District, ...]:
    """Build district records with rollups computed from the mock dataset.

    Counts are derived from the records actually present, so a district's
    ``depot_count`` always matches the depots the API serves. ``services_count``
    is left ``None`` because it is not derived in the mock (never estimated).
    """
    districts: list[District] = []
    for name, division, region, historical in _DISTRICT_DEFS:
        district_stops = [stop for stop in stops if _same_name(stop.district, name)]
        district_depots = [depot for depot in depots if _same_name(depot.district, name)]
        originating = [route for route in routes if _same_name(route.origin_district, name)]
        terminating = [route for route in routes if _same_name(route.destination_district, name)]
        traversing = [
            route
            for route in routes
            if any(
                _same_name(value, name)
                for value in (
                    route.origin_district,
                    route.destination_district,
                    *route.districts_traversed,
                )
            )
        ]
        complete = [
            route
            for route in traversing
            if route.completeness_status is CompletenessStatus.COMPLETE_VERIFIED
        ]
        districts.append(
            District(
                district_id=f"DIST_MOCK_{_slug(name)}",
                district_name=name,
                msrtc_division=division,
                msrtc_region=region,
                state="Maharashtra",
                depot_count=len(district_depots),
                stop_count=len(district_stops),
                stops_with_coords_count=sum(
                    1 for stop in district_stops if stop.latitude is not None
                ),
                routes_originating_count=len(originating),
                routes_terminating_count=len(terminating),
                routes_traversing_count=len(traversing),
                complete_routes_count=len(complete),
                partial_or_endpoint_routes_count=len(traversing) - len(complete),
                services_count=None,
                coverage_status=None,
                last_research_date=OBSERVATION_DATE,
                historical_names=historical,
                source_ids=(MOCK_SOURCE_ID,),
                notes="Mock: rollups computed from the in-memory mock dataset.",
            )
        )
    return tuple(districts)


def _build_divisions(
    districts: tuple[District, ...],
    depots: tuple[Depot, ...],
) -> tuple[Division, ...]:
    """Build divisions from the dataset's own division fields.

    Divisions are the distinct values the dataset actually carries on depots
    (``division``) and districts (``msrtc_division``); none is invented, and a
    division is kept distinct from a district.
    """
    names = {
        *(district.msrtc_division for district in districts if district.msrtc_division),
        *(depot.division for depot in depots if depot.division),
    }
    divisions: list[Division] = []
    for name in sorted(names, key=str.casefold):
        members = [district for district in districts if _same_name(district.msrtc_division, name)]
        region = next(
            (district.msrtc_region for district in members if district.msrtc_region), None
        )
        state = next((district.state for district in members if district.state), None)
        divisions.append(
            Division(
                division_id=f"DIV_MOCK_{_slug(name)}",
                name=name,
                region=region,
                state=state,
                district_count=len(members),
                depot_count=sum(1 for depot in depots if _same_name(depot.division, name)),
                source_ids=(MOCK_SOURCE_ID,),
                notes="Mock: derived from the dataset's own division fields.",
            )
        )
    return tuple(divisions)


def build_dataset() -> MockDataset:
    """Build the mock dataset (called once and cached)."""
    stops = _build_stops()
    stops_by_id = {stop.stop_id: stop for stop in stops}
    routes = _build_routes()
    depots = _build_depots()
    districts = _build_districts(stops, routes, depots)
    return MockDataset(
        routes=routes,
        stops=stops,
        route_stops=_build_route_stops(stops_by_id),
        geometries=_build_geometries(),
        services=_build_services(),
        fares=_build_fares(),
        depots=depots,
        districts=districts,
        divisions=_build_divisions(districts, depots),
    )


_DATASET: MockDataset | None = None


def get_dataset() -> MockDataset:
    """Return the shared, read-only mock dataset (built lazily once)."""
    global _DATASET
    if _DATASET is None:
        _DATASET = build_dataset()
    return _DATASET
