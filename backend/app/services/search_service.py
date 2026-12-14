"""Journey search business logic.

The algorithm lives here so it stays independent of the storage backend. It
relies on two provider primitives only: resolving a free-text place name to
stops, and looking up route stop sequences that touch those stops.
"""

from __future__ import annotations

from app.core.exceptions import BadRequestError, NotFoundError
from app.domain.models import JourneyMatch, Route, RouteStop, Stop
from app.interfaces.route_provider import RouteProvider
from app.interfaces.service_provider import ServiceProvider
from app.interfaces.stop_provider import StopProvider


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


def _with_service_count(match: JourneyMatch, count: int) -> JourneyMatch:
    return JourneyMatch(
        route=match.route,
        boarding_stop=match.boarding_stop,
        destination_stop=match.destination_stop,
        intermediate_stops=match.intermediate_stops,
        total_stops=match.total_stops,
        observed_service_count=count,
    )
