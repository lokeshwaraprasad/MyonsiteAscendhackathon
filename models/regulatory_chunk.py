from models.database import db


class RegulatoryChunk(db.Model):
    __tablename__ = "regulatory_chunks"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    document_id = db.Column(db.Integer, db.ForeignKey("regulatory_documents.id"), nullable=False, index=True)
    chunk_index = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    chunk_metadata = db.Column(db.JSON, nullable=True)

    document = db.relationship("RegulatoryDocument", back_populates="chunks")

    __table_args__ = (
        db.UniqueConstraint("document_id", "chunk_index", name="uq_doc_chunk_index"),
    )

    def to_dict(self):
        meta = self.chunk_metadata or {}
        return {
            "id": self.id,
            "document_id": self.document_id,
            "document": meta.get("document"),
            "page": meta.get("page"),
            "chunk_index": self.chunk_index,
            "text": self.text,
            "jurisdiction": meta.get("jurisdiction"),
            "metadata": self.chunk_metadata,
        }
