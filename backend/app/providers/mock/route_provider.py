"""Mock route provider backed by the in-memory mock dataset."""

from __future__ import annotations

from collections.abc import Collection

from app.domain.models import (
    CompletenessStatus,
    GeometryClass,
    Page,
    PrototypeStatus,
    Route,
    RouteGeometry,
    RouteStop,
    RouteType,
    VerificationStatus,
)
from app.interfaces.route_provider import RouteProvider
from app.providers.mock.dataset import MockDataset, get_dataset


class MockRouteProvider(RouteProvider):
    """Serve routes from the mock dataset with filtering and pagination."""

    def __init__(self, dataset: MockDataset | None = None) -> None:
        self._dataset = dataset or get_dataset()

    def list_routes(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        district: str | None = None,
        source: str | None = None,
        destination: str | None = None,
        route_type: RouteType | None = None,
        verification_status: VerificationStatus | None = None,
        completeness_status: CompletenessStatus | None = None,
        prototype_status: PrototypeStatus | None = None,
    ) -> Page[Route]:
        matches = [
            route
            for route in self._dataset.routes
            if self._matches(
                route,
                search=search,
                district=district,
                source=source,
                destination=destination,
                route_type=route_type,
                verification_status=verification_status,
                completeness_status=completeness_status,
                prototype_status=prototype_status,
            )
        ]
        matches.sort(key=lambda route: route.route_id)
        return _paginate(matches, page=page, page_size=page_size)

    def get_route(self, route_id: str) -> Route | None:
        for route in self._dataset.routes:
            if route.route_id == route_id:
                return route
        return None

    def get_route_stops(self, route_id: str) -> tuple[RouteStop, ...] | None:
        if self.get_route(route_id) is None:
            return None
        return self._dataset.route_stops.get(route_id, ())

    def get_route_geometry(self, route_id: str) -> RouteGeometry | None:
        if self.get_route(route_id) is None:
            return None
        geometry = self._dataset.geometries.get(route_id)
        if geometry is not None:
            return geometry
        return RouteGeometry(
            route_id=route_id,
            available=False,
            geometry_class=GeometryClass.UNAVAILABLE,
            official_geometry=False,
            geometry_type=None,
            coordinates=(),
            note="No geometry is available for this route in the dataset.",
        )

    def find_route_stop_sequences(
        self, *, stop_ids: Collection[str]
    ) -> tuple[tuple[Route, tuple[RouteStop, ...]], ...]:
        wanted = set(stop_ids)
        results: list[tuple[Route, tuple[RouteStop, ...]]] = []
        for route in sorted(self._dataset.routes, key=lambda item: item.route_id):
            sequence = self._dataset.route_stops.get(route.route_id, ())
            if any(stop.stop_id in wanted for stop in sequence):
                results.append((route, sequence))
        return tuple(results)

    @staticmethod
    def _matches(
        route: Route,
        *,
        search: str | None,
        district: str | None,
        source: str | None,
        destination: str | None,
        route_type: RouteType | None,
        verification_status: VerificationStatus | None,
        completeness_status: CompletenessStatus | None,
        prototype_status: PrototypeStatus | None,
    ) -> bool:
        if search is not None:
            needle = search.casefold()
            haystack = " ".join(
                value
                for value in (
                    route.route_id,
                    route.route_name,
                    route.origin_name,
                    route.destination_name,
                )
                if value
            ).casefold()
            if needle not in haystack:
                return False
        if district is not None:
            wanted = district.casefold()
            route_districts = {
                value.casefold()
                for value in (
                    route.origin_district,
                    route.destination_district,
                    *route.districts_traversed,
                )
                if value
            }
            if wanted not in route_districts:
                return False
        if source is not None and not _contains(route.origin_name, source):
            return False
        if destination is not None and not _contains(route.destination_name, destination):
            return False
        if route_type is not None and route.route_type is not route_type:
            return False
        if verification_status is not None and route.verification_status is not verification_status:
            return False
        if completeness_status is not None and route.completeness_status is not completeness_status:
            return False
        return prototype_status is None or route.prototype_status is prototype_status


def _contains(value: str | None, needle: str) -> bool:
    return value is not None and needle.casefold() in value.casefold()


def _paginate(items: list[Route], *, page: int, page_size: int) -> Page[Route]:
    start = (page - 1) * page_size
    return Page(items=tuple(items[start : start + page_size]), total=len(items))
