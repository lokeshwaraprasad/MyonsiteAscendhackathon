import logging
from datetime import datetime, timezone
from typing import Any

from config import Config
from models.database import db
from models.decision import ComplianceDecision
from models.replay import ReplayRun
from models.telemetry import TelemetryEvent
from models.vessel import Vessel
from services.audit_service import AuditService
from services.boundary_resolver import BoundaryResolver
from services.conflict_resolver import ConflictResolver
from services.hashing_service import compute_decision_hash, compute_event_id, compute_input_hash
from utils.canonical_json import canonical_json
from utils.validators import parse_timestamp

logger = logging.getLogger(__name__)


class EventProcessor:
    def __init__(
        self,
        boundary_resolver: BoundaryResolver | None = None,
        conflict_resolver: ConflictResolver | None = None,
        audit_service: AuditService | None = None,
        persist: bool = True,
    ):
        self.boundary_resolver = boundary_resolver or BoundaryResolver()
        self.conflict_resolver = conflict_resolver or ConflictResolver()
        self.audit_service = audit_service or AuditService()
        self.persist = persist

    def source_priority(self, source: str) -> int:
        try:
            return Config.SOURCE_PRIORITY.index(source)
        except ValueError:
            return len(Config.SOURCE_PRIORITY)

    def sort_events(self, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
        def sort_key(e):
            ts = parse_timestamp(e["timestamp"])
            eid = compute_event_id(
                e["vessel_id"], e["timestamp"], e["source"], e["latitude"], e["longitude"]
            )
            return (ts, self.source_priority(e["source"]), eid)

        return sorted(events, key=sort_key)

    def process_event(self, payload: dict[str, Any], force_ai_fail: bool = False) -> dict[str, Any]:
        event_id = compute_event_id(
            payload["vessel_id"],
            payload["timestamp"],
            payload["source"],
            payload["latitude"],
            payload["longitude"],
        )

        if self.persist:
            existing = db.session.get(TelemetryEvent, event_id)
            if existing:
                logger.warning("Duplicate event %s", event_id)
                return {"duplicate": True, "event_id": event_id}

        ts = parse_timestamp(payload["timestamp"])
        boundary_result = self.boundary_resolver.resolve(
            payload["latitude"],
            payload["longitude"],
            ts,
            payload.get("speed_knots"),
        )

        decision, ai_trace = self.conflict_resolver.resolve(
            vessel_id=payload["vessel_id"],
            latitude=payload["latitude"],
            longitude=payload["longitude"],
            timestamp=payload["timestamp"],
            source=payload["source"],
            speed_knots=payload.get("speed_knots"),
            boundary_result=boundary_result,
            force_ai_fail=force_ai_fail,
        )

        decision_hash = compute_decision_hash({**decision, "event_id": event_id})
        decision["decision_hash"] = decision_hash
        decision_time = datetime.now(timezone.utc)

        if self.persist:
            vessel = db.session.get(Vessel, payload["vessel_id"])
            if not vessel:
                vessel = Vessel(vessel_id=payload["vessel_id"], name=payload["vessel_id"])
                db.session.add(vessel)

            event = TelemetryEvent(
                event_id=event_id,
                vessel_id=payload["vessel_id"],
                latitude=payload["latitude"],
                longitude=payload["longitude"],
                timestamp=ts,
                source=payload["source"],
                speed_knots=payload.get("speed_knots"),
            )
            db.session.add(event)

            vessel.last_latitude = payload["latitude"]
            vessel.last_longitude = payload["longitude"]
            vessel.last_timestamp = ts
            vessel.last_source = payload["source"]
            vessel.last_speed_knots = payload.get("speed_knots")
            vessel.last_status = decision["status"]
            vessel.updated_at = datetime.now(timezone.utc)

            comp = ComplianceDecision(
                event_id=event_id,
                vessel_id=payload["vessel_id"],
                decision_time=decision_time,
                status=decision["status"],
                reason=decision["reason"],
                boundary_id=decision.get("boundary_id"),
                evidence=decision.get("evidence"),
                decision_hash=decision_hash,
            )
            db.session.add(comp)
            db.session.flush()

            if ai_trace:
                ai_trace["decision_hash"] = decision_hash

            self.audit_service.create_audit(
                event_id=event_id,
                decision_time=decision_time,
                input_events=[payload],
                decision=decision,
                ai_trace=ai_trace,
                decision_id=comp.id,
                commit=False,
            )
            db.session.commit()

        return {
            "event_id": event_id,
            "decision": decision,
            "ai_trace": ai_trace,
            "boundary_matches": boundary_result["matches"],
        }
