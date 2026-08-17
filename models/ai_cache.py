from datetime import datetime, timezone

from models.database import db


class AIDecisionCache(db.Model):
    """Cache Gemini responses keyed by canonical input hash for determinism."""

    __tablename__ = "ai_decision_cache"

    input_hash = db.Column(db.String(64), primary_key=True)
    response_json = db.Column(db.JSON, nullable=False)
    model = db.Column(db.String(128), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
