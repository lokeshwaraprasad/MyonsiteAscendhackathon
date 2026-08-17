from datetime import datetime, timezone

from models.database import db


class TelemetryEvent(db.Model):
    __tablename__ = "telemetry_events"

    event_id = db.Column(db.String(64), primary_key=True)
    vessel_id = db.Column(db.String(64), db.ForeignKey("vessels.vessel_id"), nullable=False, index=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    source = db.Column(db.String(32), nullable=False)
    speed_knots = db.Column(db.Float, nullable=True)
    received_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    vessel = db.relationship("Vessel", back_populates="events")
    decision = db.relationship("ComplianceDecision", back_populates="event", uselist=False)

    __table_args__ = (
        db.UniqueConstraint("vessel_id", "timestamp", "source", name="uq_vessel_ts_source"),
        db.Index("ix_telemetry_vessel_timestamp", "vessel_id", "timestamp"),
    )

    def to_dict(self):
        return {
            "event_id": self.event_id,
            "vessel_id": self.vessel_id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "timestamp": self.timestamp.isoformat(),
            "source": self.source,
            "speed_knots": self.speed_knots,
            "received_at": self.received_at.isoformat() if self.received_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
