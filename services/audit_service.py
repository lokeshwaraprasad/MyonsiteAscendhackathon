import logging
from datetime import datetime, timezone
from typing import Any

from models.audit import AuditLog
from models.database import db
from services.hashing_service import compute_decision_hash

logger = logging.getLogger(__name__)


class AuditService:
    def create_audit(
        self,
        event_id: str,
        decision_time: datetime,
        input_events: list[dict[str, Any]],
        decision: dict[str, Any],
        ai_trace: dict[str, Any] | None = None,
        decision_id: int | None = None,
        commit: bool = False,
    ) -> AuditLog:
        decision_hash = decision.get("decision_hash") or compute_decision_hash(decision)
        audit = AuditLog(
            event_id=event_id,
            decision_id=decision_id,
            decision_time=decision_time,
            input_events=input_events,
            resolved_status=decision["status"],
            reason=decision["reason"],
            ai_decision_trace=ai_trace,
            decision_hash=decision_hash,
        )
        db.session.add(audit)
        if commit:
            db.session.commit()
        logger.info("Audit log created for event %s", event_id)
        return audit

    def get_by_event_id(self, event_id: str) -> AuditLog | None:
        return AuditLog.query.filter_by(event_id=event_id).order_by(AuditLog.id.desc()).first()
