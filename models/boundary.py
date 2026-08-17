from datetime import datetime, timezone

from models.database import db


class Boundary(db.Model):
    __tablename__ = "boundaries"

    boundary_id = db.Column(db.String(64), primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    jurisdiction = db.Column(db.String(128), nullable=False, index=True)
    valid_from = db.Column(db.DateTime(timezone=True), nullable=True)
    valid_to = db.Column(db.DateTime(timezone=True), nullable=True)
    geometry = db.Column(db.Text, nullable=False)
    priority = db.Column(db.Integer, default=0, nullable=False)
    source = db.Column(db.String(128), nullable=False)
    rule_type = db.Column(db.String(64), nullable=False)
    rule_description = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    rules = db.relationship("BoundaryRule", back_populates="boundary", lazy="dynamic")

    def to_dict(self):
        return {
            "boundary_id": self.boundary_id,
            "name": self.name,
            "jurisdiction": self.jurisdiction,
            "valid_from": self.valid_from.isoformat() if self.valid_from else None,
            "valid_to": self.valid_to.isoformat() if self.valid_to else None,
            "geometry": self.geometry,
            "priority": self.priority,
            "source": self.source,
            "rule_type": self.rule_type,
            "rule_description": self.rule_description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
