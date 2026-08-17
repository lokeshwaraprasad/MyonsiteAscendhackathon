from flask import Blueprint, jsonify

from models.database import db
from models.decision import ComplianceDecision
from models.telemetry import TelemetryEvent
from models.vessel import Vessel

vessels_bp = Blueprint("vessels", __name__)


@vessels_bp.route("/api/vessels", methods=["GET"])
def list_vessels():
    vessels = Vessel.query.order_by(Vessel.vessel_id).all()
    return jsonify({"success": True, "vessels": [v.to_dict() for v in vessels]})


@vessels_bp.route("/api/vessels/<vessel_id>", methods=["GET"])
def get_vessel(vessel_id):
    vessel = db.session.get(Vessel, vessel_id)
    if not vessel:
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Vessel not found"}}), 404
    return jsonify({"success": True, "vessel": vessel.to_dict()})


@vessels_bp.route("/api/vessels/<vessel_id>/history", methods=["GET"])
def vessel_history(vessel_id):
    vessel = db.session.get(Vessel, vessel_id)
    if not vessel:
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Vessel not found"}}), 404

    events = (
        TelemetryEvent.query.filter_by(vessel_id=vessel_id)
        .order_by(TelemetryEvent.timestamp.desc())
        .all()
    )
    decisions = (
        ComplianceDecision.query.filter_by(vessel_id=vessel_id)
        .order_by(ComplianceDecision.decision_time.desc())
        .all()
    )
    return jsonify(
        {
            "success": True,
            "vessel_id": vessel_id,
            "events": [e.to_dict() for e in events],
            "decisions": [d.to_dict() for d in decisions],
        }
    )
