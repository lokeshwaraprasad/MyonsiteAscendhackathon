import json

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from config import Config
from models.boundary import Boundary
from models.boundary_rule import BoundaryRule
from models.database import db

boundaries_bp = Blueprint("boundaries", __name__)


@boundaries_bp.route("/api/boundaries", methods=["GET"])
def list_boundaries():
    boundaries = Boundary.query.order_by(Boundary.boundary_id).all()
    return jsonify({"success": True, "boundaries": [b.to_dict() for b in boundaries]})


@boundaries_bp.route("/api/boundaries/<boundary_id>", methods=["GET"])
def get_boundary(boundary_id):
    boundary = db.session.get(Boundary, boundary_id)
    if not boundary:
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Boundary not found"}}), 404
    return jsonify({"success": True, "boundary": boundary.to_dict()})


@boundaries_bp.route("/api/boundaries/import", methods=["POST"])
def import_boundaries():
    if "file" in request.files:
        file = request.files["file"]
        if not file.filename:
            return jsonify({"success": False, "error": {"code": "INVALID_FILE", "message": "No file selected"}}), 400
        filename = secure_filename(file.filename)
        if not (filename.endswith(".geojson") or filename.endswith(".json")):
            return jsonify({"success": False, "error": {"code": "INVALID_FILE", "message": "Only GeoJSON/JSON allowed"}}), 400
        content = file.read().decode("utf-8")
        data = json.loads(content)
    else:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"success": False, "error": {"code": "INVALID_PAYLOAD", "message": "GeoJSON required"}}), 400

    imported = []
    features = data.get("features", [data]) if data.get("type") == "FeatureCollection" else [data]
    for feature in features:
        props = feature.get("properties", {})
        boundary_id = props.get("boundary_id") or props.get("id")
        if not boundary_id:
            continue
        geom = json.dumps(feature.get("geometry", feature))
        boundary = db.session.get(Boundary, boundary_id)
        if not boundary:
            boundary = Boundary(boundary_id=boundary_id)
            db.session.add(boundary)
        boundary.name = props.get("name", boundary_id)
        boundary.jurisdiction = props.get("jurisdiction", "Regional Council")
        boundary.geometry = geom
        boundary.priority = int(props.get("priority", 5))
        boundary.source = props.get("source", "import")
        boundary.rule_type = props.get("rule_type", "Restricted Zone")
        boundary.rule_description = props.get("rule_description", "")
        if props.get("valid_from"):
            from utils.validators import parse_timestamp

            boundary.valid_from = parse_timestamp(props["valid_from"])
        if props.get("valid_to"):
            from utils.validators import parse_timestamp

            boundary.valid_to = parse_timestamp(props["valid_to"])
        imported.append(boundary_id)

    db.session.commit()
    return jsonify({"success": True, "imported": imported, "count": len(imported)})
