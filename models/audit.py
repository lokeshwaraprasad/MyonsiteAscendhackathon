from datetime import datetime, timezone

from models.database import db


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_id = db.Column(db.String(64), nullable=False, index=True)
    decision_id = db.Column(db.Integer, db.ForeignKey("compliance_decisions.id"), nullable=True)
    decision_time = db.Column(db.DateTime(timezone=True), nullable=False)
    input_events = db.Column(db.JSON, nullable=False)
    resolved_status = db.Column(db.String(32), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    ai_decision_trace = db.Column(db.JSON, nullable=True)
    decision_hash = db.Column(db.String(64), nullable=False, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    decision = db.relationship("ComplianceDecision", back_populates="audit_log")

    def to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "decision_id": self.decision_id,
            "decision_time": self.decision_time.isoformat(),
            "input_events": self.input_events,
            "resolved_status": self.resolved_status,
            "reason": self.reason,
            "ai_decision_trace": self.ai_decision_trace,
            "decision_hash": self.decision_hash,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
