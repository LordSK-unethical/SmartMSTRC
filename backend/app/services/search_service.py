"""Journey search business logic.

The algorithm lives here so it stays independent of the storage backend. It
relies on two provider primitives only: resolving a free-text place name to
stops, and looking up route stop sequences that touch those stops.
"""

from __future__ import annotations

from app.core.exceptions import BadRequestError, NotFoundError
from app.domain.models import JourneyMatch, JourneyPlan, Route, RouteStop, Stop
from app.interfaces.route_provider import RouteProvider
from app.interfaces.service_provider import ServiceProvider
from app.interfaces.stop_provider import StopProvider

#: Upper bound on two-leg candidate pairs examined per request. Prevents a
#: broad place-name resolution (many stops) from turning into a combinatorial
#: blow-up; direct journeys are unaffected and always fully evaluated.
_MAX_TWO_LEG_CANDIDATES = 4000


class SearchService:
    """Find routes that carry a passenger from one place to a later one."""

    def __init__(
        self,
        route_provider: RouteProvider,
        stop_provider: StopProvider,
        service_provider: ServiceProvider,
    ) -> None:
        self._routes = route_provider
        self._stops = stop_provider
        self._services = service_provider

    def search_journeys(
        self,
        *,
        origin: str,
        destination: str,
        limit: int,
    ) -> tuple[JourneyMatch, ...]:
        origin_query = (origin or "").strip()
        destination_query = (destination or "").strip()
        if not origin_query or not destination_query:
            raise BadRequestError(
                "Both 'from' and 'to' must be provided.",
                details={"from": origin, "to": destination},
            )
        if origin_query.casefold() == destination_query.casefold():
            raise BadRequestError(
                "Origin and destination must be different places.",
                details={"from": origin_query, "to": destination_query},
            )

        origin_stops = self._resolve_stops(origin_query, role="origin")
        destination_stops = self._resolve_stops(destination_query, role="destination")

        origin_ids = {stop.stop_id for stop in origin_stops}
        destination_ids = {stop.stop_id for stop in destination_stops}

        matches: list[JourneyMatch] = []
        for route, sequence in self._routes.find_route_stop_sequences(
            stop_ids=origin_ids | destination_ids
        ):
            match = _match_sequence(
                route=route,
                sequence=sequence,
                origin_ids=origin_ids,
                destination_ids=destination_ids,
            )
            if match is None:
                continue
            matches.append(match)

        # Deterministic ordering: earliest boarding, then route id.
        matches.sort(key=lambda item: (item.boarding_stop.stop_sequence, item.route.route_id))

        # Service counts are queried only for the matches actually returned,
        # after sorting and slicing — never for discarded candidates.
        limited = matches[:limit]
        return tuple(
            _with_service_count(
                match,
                self._services.list_services(
                    route_id=match.route.route_id, page=1, page_size=1
                ).total,
            )
            for match in limited
        )

    def plan_journeys(
        self,
        *,
        origin: str,
        destination: str,
        limit: int,
        max_legs: int = 2,
    ) -> tuple[JourneyPlan, ...]:
        """Plan direct journeys, plus one-transfer journeys when ``max_legs>=2``.

        Two-leg plans respect stop ordering on both legs, transfer at a stop
        served by both routes with alighting/boarding allowed (explicit
        ``False`` only — unknown stays unknown), never reuse the same route
        for both legs, and never invent timings: plans are route-based
        suggestions over observed services. Direct plans always sort first.
        """
        origin_query = (origin or "").strip()
        destination_query = (destination or "").strip()
        if not origin_query or not destination_query:
            raise BadRequestError(
                "Both 'from' and 'to' must be provided.",
                details={"from": origin, "to": destination},
            )
        if origin_query.casefold() == destination_query.casefold():
            raise BadRequestError(
                "Origin and destination must be different places.",
                details={"from": origin_query, "to": destination_query},
            )
        if max_legs not in (1, 2):
            raise BadRequestError(
                "max_legs must be 1 or 2.",
                details={"max_legs": max_legs},
            )

        origin_ids = {s.stop_id for s in self._resolve_stops(origin_query, role="origin")}
        destination_ids = {
            s.stop_id for s in self._resolve_stops(destination_query, role="destination")
        }

        sequences = {
            route.route_id: (route, sequence)
            for route, sequence in self._routes.find_route_stop_sequences(
                stop_ids=origin_ids | destination_ids
            )
        }

        direct: list[JourneyMatch] = []
        for route, sequence in sequences.values():
            match = _match_sequence(
                route=route,
                sequence=sequence,
                origin_ids=origin_ids,
                destination_ids=destination_ids,
            )
            if match is not None:
                direct.append(match)
        direct.sort(key=lambda m: (m.boarding_stop.stop_sequence, m.route.route_id))
        plans: list[JourneyPlan] = [JourneyPlan(legs=(m,)) for m in direct]

        if max_legs == 2:
            plans.extend(
                _two_leg_plans(
                    sequences=sequences,
                    origin_ids=origin_ids,
                    destination_ids=destination_ids,
                    direct_route_ids={m.route.route_id for m in direct},
                )
            )

        limited = plans[:limit]
        return tuple(self._with_service_counts(plan) for plan in limited)

    def _with_service_counts(self, plan: JourneyPlan) -> JourneyPlan:
        return JourneyPlan(
            legs=tuple(
                _with_service_count(
                    leg,
                    self._services.list_services(
                        route_id=leg.route.route_id, page=1, page_size=1
                    ).total,
                )
                for leg in plan.legs
            )
        )

    def _resolve_stops(self, query: str, *, role: str) -> tuple[Stop, ...]:
        stops = self._stops.find_stops_by_name(query)
        if not stops:
            raise NotFoundError(
                f"No stop matches the {role} '{query}'.",
                details={"role": role, "query": query},
            )
        return stops


def _match_sequence(
    *,
    route: Route,
    sequence: tuple[RouteStop, ...],
    origin_ids: set[str],
    destination_ids: set[str],
) -> JourneyMatch | None:
    """Return the first valid boarding→destination pair in ``sequence``."""
    boarding_index: int | None = None
    for index, stop in enumerate(sequence):
        if stop.stop_id in origin_ids:
            boarding_index = index
            break
    if boarding_index is None:
        return None

    for index in range(boarding_index + 1, len(sequence)):
        stop = sequence[index]
        if stop.stop_id in destination_ids:
            return JourneyMatch(
                route=route,
                boarding_stop=sequence[boarding_index],
                destination_stop=stop,
                intermediate_stops=tuple(sequence[boarding_index + 1 : index]),
                total_stops=len(sequence),
            )
    return None


def _first_index(sequence: tuple[RouteStop, ...], stop_ids: set[str]) -> int | None:
    for index, stop in enumerate(sequence):
        if stop.stop_id in stop_ids:
            return index
    return None


def _leg(
    route: Route,
    sequence: tuple[RouteStop, ...],
    start: int,
    end: int,
) -> JourneyMatch:
    return JourneyMatch(
        route=route,
        boarding_stop=sequence[start],
        destination_stop=sequence[end],
        intermediate_stops=tuple(sequence[start + 1 : end]),
        total_stops=len(sequence),
    )


def _two_leg_plans(
    *,
    sequences: dict[str, tuple[Route, tuple[RouteStop, ...]]],
    origin_ids: set[str],
    destination_ids: set[str],
    direct_route_ids: set[str],
) -> list[JourneyPlan]:
    """Enumerate one-transfer plans: origin route → transfer stop → destination route."""
    # Destination side: transfer stop_id -> [(route, sequence, dest_index)]
    dest_side: dict[str, list[tuple[Route, tuple[RouteStop, ...], int]]] = {}
    for route, sequence in sequences.values():
        dest_index = _first_index(sequence, destination_ids)
        if dest_index is None:
            continue
        for index in range(dest_index):
            stop = sequence[index]
            if stop.boarding_allowed is False:
                continue
            dest_side.setdefault(stop.stop_id, []).append((route, sequence, dest_index))

    plans: list[JourneyPlan] = []
    seen: set[tuple[str, str, str]] = set()
    examined = 0
    for route1, sequence1 in sorted(sequences.values(), key=lambda item: item[0].route_id):
        boarding_index = _first_index(sequence1, origin_ids)
        if boarding_index is None:
            continue
        for transfer_index in range(boarding_index + 1, len(sequence1)):
            transfer = sequence1[transfer_index]
            if transfer.alighting_allowed is False:
                continue
            if transfer.stop_id in origin_ids or transfer.stop_id in destination_ids:
                continue
            for route2, sequence2, dest_index in dest_side.get(transfer.stop_id, []):
                examined += 1
                if examined > _MAX_TWO_LEG_CANDIDATES:
                    return _sort_plans(plans)
                if route2.route_id == route1.route_id:
                    continue
                # A route that already serves origin->destination directly is
                # represented by its direct plan; don't duplicate it as a leg.
                if route1.route_id in direct_route_ids and route2.route_id in direct_route_ids:
                    continue
                key = (route1.route_id, transfer.stop_id, route2.route_id)
                if key in seen:
                    continue
                seen.add(key)
                transfer2_index = _first_index(sequence2, {transfer.stop_id})
                if transfer2_index is None or transfer2_index >= dest_index:
                    continue
                plans.append(
                    JourneyPlan(
                        legs=(
                            _leg(route1, sequence1, boarding_index, transfer_index),
                            _leg(route2, sequence2, transfer2_index, dest_index),
                        )
                    )
                )
    return _sort_plans(plans)


def _sort_plans(plans: list[JourneyPlan]) -> list[JourneyPlan]:
    plans.sort(
        key=lambda plan: (
            plan.intermediate_count,
            plan.legs[0].route.route_id,
            plan.legs[-1].route.route_id,
            plan.transfer_stop_id or "",
        )
    )
    return plans


def _with_service_count(match: JourneyMatch, count: int) -> JourneyMatch:
    return JourneyMatch(
        route=match.route,
        boarding_stop=match.boarding_stop,
        destination_stop=match.destination_stop,
        intermediate_stops=match.intermediate_stops,
        total_stops=match.total_stops,
        observed_service_count=count,
    )
