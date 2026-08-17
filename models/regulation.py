from datetime import datetime, timezone

from models.database import db


class RegulatoryDocument(db.Model):
    __tablename__ = "regulatory_documents"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    filename = db.Column(db.String(256), nullable=False, unique=True)
    title = db.Column(db.String(256), nullable=False)
    jurisdiction = db.Column(db.String(128), nullable=False, index=True)
    uploaded_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    file_hash = db.Column(db.String(64), nullable=False, unique=True)

    chunks = db.relationship("RegulatoryChunk", back_populates="document", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "title": self.title,
            "jurisdiction": self.jurisdiction,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
            "file_hash": self.file_hash,
            "chunk_count": self.chunks.count(),
        }
