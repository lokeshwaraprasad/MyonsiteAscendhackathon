from typing import Any

from services.geospatial_engine import BoundaryResolutionEngine


class BoundaryResolver:
    def __init__(self, engine: BoundaryResolutionEngine | None = None):
        self.engine = engine or BoundaryResolutionEngine()

    def resolve(
        self,
        latitude: float,
        longitude: float,
        timestamp,
        speed_knots: float | None = None,
    ) -> dict[str, Any]:
        matches = self.engine.find_active_boundaries(latitude, longitude, timestamp)
        conflict = self.engine.detect_conflicts(matches)
        deterministic = self.engine.deterministic_resolve(matches, speed_knots)
        return {
            "matches": matches,
            "conflict": conflict,
            "deterministic_decision": deterministic,
            "sorted_matches": self.engine.sort_by_precedence(matches),
        }
