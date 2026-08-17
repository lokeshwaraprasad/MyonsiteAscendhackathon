from flask import Blueprint, jsonify

from models.database import db
from models.audit import AuditLog
from models.decision import ComplianceDecision
from services.audit_service import AuditService

decisions_bp = Blueprint("decisions", __name__)
audit_service = AuditService()


@decisions_bp.route("/api/decisions", methods=["GET"])
def list_decisions():
    decisions = ComplianceDecision.query.order_by(ComplianceDecision.id.desc()).all()
    return jsonify({"success": True, "decisions": [d.to_dict() for d in decisions]})


@decisions_bp.route("/api/decisions/<int:decision_id>", methods=["GET"])
def get_decision(decision_id):
    decision = db.session.get(ComplianceDecision, decision_id)
    if not decision:
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Decision not found"}}), 404
    return jsonify({"success": True, "decision": decision.to_dict()})


@decisions_bp.route("/api/audit/<event_id>", methods=["GET"])
def get_audit(event_id):
    audit = audit_service.get_by_event_id(event_id)
    if not audit:
        return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "Audit not found"}}), 404
    return jsonify({"success": True, "audit": audit.to_dict()})
