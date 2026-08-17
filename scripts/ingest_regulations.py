"""Ingest regulatory PDFs from data/regulations/."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app
from config import Config
from scripts.generate_fixtures import main as generate_pdfs
from services.regulation_ingestion import RegulationIngestionService


def main():
    app = create_app()
    with app.app_context():
        generate_pdfs()
        service = RegulationIngestionService()
        results = service.ingest_directory(Config.REGULATIONS_DIR)
        for r in results:
            print(r)


if __name__ == "__main__":
    main()
