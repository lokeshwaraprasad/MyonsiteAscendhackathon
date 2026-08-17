from datetime import datetime, timezone

from models.database import db


class Vessel(db.Model):
    __tablename__ = "vessels"

    vessel_id = db.Column(db.String(64), primary_key=True)
    name = db.Column(db.String(128), nullable=True)
    vessel_type = db.Column(db.String(64), nullable=True)
    flag = db.Column(db.String(64), nullable=True)
    last_latitude = db.Column(db.Float, nullable=True)
    last_longitude = db.Column(db.Float, nullable=True)
    last_timestamp = db.Column(db.DateTime(timezone=True), nullable=True)
    last_source = db.Column(db.String(32), nullable=True)
    last_speed_knots = db.Column(db.Float, nullable=True)
    last_status = db.Column(db.String(32), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    events = db.relationship("TelemetryEvent", back_populates="vessel", lazy="dynamic")
    decisions = db.relationship("ComplianceDecision", back_populates="vessel", lazy="dynamic")

    def to_dict(self):
        return {
            "vessel_id": self.vessel_id,
            "name": self.name,
            "vessel_type": self.vessel_type,
            "flag": self.flag,
            "last_latitude": self.last_latitude,
            "last_longitude": self.last_longitude,
            "last_timestamp": self.last_timestamp.isoformat() if self.last_timestamp else None,
            "last_source": self.last_source,
            "last_speed_knots": self.last_speed_knots,
            "last_status": self.last_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
