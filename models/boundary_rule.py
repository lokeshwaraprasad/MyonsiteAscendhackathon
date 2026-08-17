from datetime import datetime, timezone

from models.database import db


class BoundaryRule(db.Model):
    __tablename__ = "boundary_rules"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    boundary_id = db.Column(db.String(64), db.ForeignKey("boundaries.boundary_id"), nullable=False, index=True)
    rule_type = db.Column(db.String(64), nullable=False)
    rule_description = db.Column(db.Text, nullable=True)
    precedence_weight = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    boundary = db.relationship("Boundary", back_populates="rules")

    def to_dict(self):
        return {
            "id": self.id,
            "boundary_id": self.boundary_id,
            "rule_type": self.rule_type,
            "rule_description": self.rule_description,
            "precedence_weight": self.precedence_weight,
        }
