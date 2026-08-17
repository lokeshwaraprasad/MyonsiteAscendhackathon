from datetime import datetime, timezone

from models.database import db


class ReplayRun(db.Model):
    __tablename__ = "replay_runs"

    replay_id = db.Column(db.String(64), primary_key=True)
    replay_timestamp = db.Column(db.DateTime(timezone=True), nullable=False)
    input_hash = db.Column(db.String(64), nullable=False, index=True)
    output_hash = db.Column(db.String(64), nullable=False, index=True)
    result_payload = db.Column(db.JSON, nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def to_dict(self):
        return {
            "replay_id": self.replay_id,
            "replay_timestamp": self.replay_timestamp.isoformat(),
            "input_hash": self.input_hash,
            "output_hash": self.output_hash,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
