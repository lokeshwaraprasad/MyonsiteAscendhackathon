from pathlib import Path

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from config import Config
from models.regulation import RegulatoryDocument
from services.regulation_ingestion import RegulationIngestionService

regulations_bp = Blueprint("regulations", __name__)
ingestion = RegulationIngestionService()


@regulations_bp.route("/api/regulations", methods=["GET"])
def list_regulations():
    docs = RegulatoryDocument.query.order_by(RegulatoryDocument.id).all()
    return jsonify({"success": True, "documents": [d.to_dict() for d in docs]})


@regulations_bp.route("/api/regulations/ingest", methods=["POST"])
def ingest_regulations():
    Config.REGULATIONS_DIR.mkdir(parents=True, exist_ok=True)
    Config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    if "file" in request.files:
        file = request.files["file"]
        if not file.filename:
            return jsonify({"success": False, "error": {"code": "INVALID_FILE", "message": "No file"}}), 400
        filename = secure_filename(file.filename)
        if not filename.lower().endswith(".pdf"):
            return jsonify({"success": False, "error": {"code": "INVALID_FILE", "message": "PDF only"}}), 400
        save_path = Config.UPLOAD_DIR / filename
        file.save(save_path)
        result = ingestion.ingest_file(
            save_path,
            jurisdiction=request.form.get("jurisdiction"),
            title=request.form.get("title"),
        )
        return jsonify({"success": True, **result})

    results = ingestion.ingest_directory(Config.REGULATIONS_DIR)
    return jsonify({"success": True, "results": results})


@regulations_bp.route("/api/regulations/reindex", methods=["POST"])
def reindex():
    count = ingestion.reindex()
    return jsonify({"success": True, "index_size": count})
