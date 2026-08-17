from datetime import datetime, timezone

from models.database import db


class ComplianceDecision(db.Model):
    __tablename__ = "compliance_decisions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_id = db.Column(
        db.String(64),
        db.ForeignKey("telemetry_events.event_id"),
        nullable=False,
        unique=True,
        index=True,
    )
    vessel_id = db.Column(db.String(64), db.ForeignKey("vessels.vessel_id"), nullable=False, index=True)
    decision_time = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(db.String(32), nullable=False, index=True)
    reason = db.Column(db.Text, nullable=False)
    boundary_id = db.Column(db.String(64), nullable=True)
    evidence = db.Column(db.JSON, nullable=True)
    decision_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)

    event = db.relationship("TelemetryEvent", back_populates="decision")
    vessel = db.relationship("Vessel", back_populates="decisions")
    audit_log = db.relationship("AuditLog", back_populates="decision", uselist=False)

    def to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "vessel_id": self.vessel_id,
            "decision_time": self.decision_time.isoformat(),
            "status": self.status,
            "reason": self.reason,
            "boundary_id": self.boundary_id,
            "evidence": self.evidence,
            "decision_hash": self.decision_hash,
        }
