import logging
from pathlib import Path

from models.database import db
from models.regulation import RegulatoryDocument
from models.regulatory_chunk import RegulatoryChunk
from services.hashing_service import file_sha256
from services.pdf_service import chunk_text, extract_pdf_text
from services.rag_service import RAGService

logger = logging.getLogger(__name__)

JURISDICTION_MAP = {
    "port_regulations": "Port Authority",
    "regional_maritime_code": "Regional Council",
    "un_maritime_convention": "UN Convention",
}


def infer_jurisdiction(filename: str, title: str | None = None) -> str:
    lower = filename.lower()
    for key, jur in JURISDICTION_MAP.items():
        if key in lower:
            return jur
    if title:
        for key, jur in JURISDICTION_MAP.items():
            if key.replace("_", " ") in title.lower():
                return jur
    return "Regional Council"


def infer_title(filename: str) -> str:
    stem = Path(filename).stem.replace("_", " ").title()
    return f"DEMO / SAMPLE REGULATION — {stem}"


class RegulationIngestionService:
    def __init__(self, rag: RAGService | None = None):
        self.rag = rag or RAGService()

    def ingest_file(self, path: Path, jurisdiction: str | None = None, title: str | None = None) -> dict:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(str(path))

        fhash = file_sha256(path)
        existing = RegulatoryDocument.query.filter_by(file_hash=fhash).first()
        if existing:
            return {"status": "skipped", "document": existing.to_dict()}

        filename = path.name
        doc_title = title or infer_title(filename)
        jur = jurisdiction or infer_jurisdiction(filename, doc_title)

        doc = RegulatoryDocument(
            filename=filename,
            title=doc_title,
            jurisdiction=jur,
            file_hash=fhash,
        )
        db.session.add(doc)
        db.session.flush()

        pages = extract_pdf_text(path)
        chunk_index = 0
        for page_num, page_text in pages:
            for chunk in chunk_text(page_text):
                rc = RegulatoryChunk(
                    document_id=doc.id,
                    chunk_index=chunk_index,
                    text=chunk,
                    chunk_metadata={
                        "document": filename,
                        "page": page_num,
                        "jurisdiction": jur,
                    },
                )
                db.session.add(rc)
                chunk_index += 1

        db.session.commit()
        count = self.rag.rebuild_index()
        logger.info("Ingested %s with %d chunks", filename, chunk_index)
        return {"status": "ingested", "document": doc.to_dict(), "chunks": chunk_index, "index_size": count}

    def ingest_directory(self, directory: Path) -> list[dict]:
        results = []
        for pdf in sorted(Path(directory).glob("*.pdf")):
            results.append(self.ingest_file(pdf))
        return results

    def reindex(self) -> int:
        return self.rag.rebuild_index()
