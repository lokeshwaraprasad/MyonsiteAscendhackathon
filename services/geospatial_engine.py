import logging
import re
from datetime import datetime
from typing import Any

from config import Config
from models.boundary import Boundary
from utils.geojson_utils import geometry_area, parse_geojson_geometry, point_in_geometry

logger = logging.getLogger(__name__)

JURISDICTION_PRIORITY = {
    "Port Authority": 3,
    "Regional Council": 2,
    "UN Convention": 1,
}

COMPLIANT_RULES = {"Permitted Transit", "Port Entry Required"}
VIOLATION_RULES = {"No Anchoring", "No Fishing", "Restricted Zone", "Speed Limit"}


class BoundaryResolutionEngine:
    def __init__(self, boundaries: list[Boundary] | None = None):
        self._boundaries = boundaries

    def get_boundaries(self) -> list[Boundary]:
        if self._boundaries is not None:
            return self._boundaries
        return Boundary.query.all()

    def find_active_boundaries(
        self,
        latitude: float,
        longitude: float,
        timestamp: datetime,
    ) -> list[dict[str, Any]]:
        matches = []
        for boundary in self.get_boundaries():
            if not self._is_temporally_valid(boundary, timestamp):
                continue
            try:
                geom = parse_geojson_geometry(boundary.geometry)
            except Exception:
                logger.exception("Invalid geometry for boundary %s", boundary.boundary_id)
                continue
            if point_in_geometry(latitude, longitude, geom):
                area = geometry_area(geom)
                matches.append(
                    {
                        "boundary_id": boundary.boundary_id,
                        "name": boundary.name,
                        "jurisdiction": boundary.jurisdiction,
                        "valid_from": boundary.valid_from.isoformat() if boundary.valid_from else None,
                        "valid_to": boundary.valid_to.isoformat() if boundary.valid_to else None,
                        "priority": boundary.priority,
                        "source": boundary.source,
                        "rule_type": boundary.rule_type,
                        "rule_description": boundary.rule_description,
                        "geometry_area": area,
                    }
                )
        logger.info("Boundary matches for (%.4f, %.4f): %d", latitude, longitude, len(matches))
        return matches

    @staticmethod
    def _is_temporally_valid(boundary: Boundary, timestamp: datetime) -> bool:
        from datetime import timezone as _tz

        def _ensure_aware(dt: datetime) -> datetime:
            if dt is None:
                return dt
            if dt.tzinfo is None:
                return dt.replace(tzinfo=_tz.utc)
            return dt

        ts = _ensure_aware(timestamp)
        if boundary.valid_from:
            vf = _ensure_aware(boundary.valid_from)
            if ts < vf:
                return False
        if boundary.valid_to:
            vt = _ensure_aware(boundary.valid_to)
            if ts > vt:
                return False
        return True

    def detect_conflicts(self, matches: list[dict[str, Any]]) -> bool:
        if len(matches) <= 1:
            return False
        rule_types = {m["rule_type"] for m in matches}
        has_compliant = bool(rule_types & COMPLIANT_RULES)
        has_violation = bool(rule_types & VIOLATION_RULES)
        if has_compliant and has_violation:
            return True
        if len(rule_types) > 1 and "Restricted Zone" in rule_types:
            return True
        return len({m["rule_type"] for m in matches}) > 1

    def sort_by_precedence(self, matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
        def sort_key(m: dict[str, Any]):
            jur_score = JURISDICTION_PRIORITY.get(m["jurisdiction"], 0)
            specificity = -m.get("geometry_area", 0)
            return (-jur_score, -m.get("priority", 0), specificity, m["boundary_id"])

        return sorted(matches, key=sort_key)

    def rule_based_status(self, boundary: dict[str, Any], speed_knots: float | None) -> str:
        rule = boundary["rule_type"]
        if rule in COMPLIANT_RULES:
            return "Compliant"
        if rule == "Speed Limit":
            if speed_knots is not None and speed_knots > 10:
                return "Violation"
            return "Compliant"
        if rule in VIOLATION_RULES:
            return "Violation"
        return "Conflict"

    def deterministic_resolve(
        self,
        matches: list[dict[str, Any]],
        speed_knots: float | None,
    ) -> dict[str, Any] | None:
        if not matches:
            return {
                "status": "Compliant",
                "reason": "Vessel is outside all active maritime boundaries.",
                "boundary_id": None,
                "evidence": [],
            }
        sorted_matches = self.sort_by_precedence(matches)
        if not self.detect_conflicts(matches):
            top = sorted_matches[0]
            status = self.rule_based_status(top, speed_knots)
            return {
                "status": status,
                "reason": f"Single active boundary '{top['name']}' applies with rule '{top['rule_type']}'.",
                "boundary_id": top["boundary_id"],
                "evidence": [],
            }
        return None
