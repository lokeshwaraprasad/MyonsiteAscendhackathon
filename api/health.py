import logging
from datetime import datetime, timezone

from flask import Blueprint, jsonify
from sqlalchemy import text

from config import Config
from models.audit import AuditLog
from models.boundary import Boundary
from models.database import db
from models.decision import ComplianceDecision
from models.regulatory_chunk import RegulatoryChunk
from models.telemetry import TelemetryEvent
from models.vessel import Vessel
from services.rag_service import RAGService

health_bp = Blueprint("health", __name__)
logger = logging.getLogger(__name__)


@health_bp.route("/api/health", methods=["GET"])
def health():
    try:
        db.session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    chunk_count = RegulatoryChunk.query.count()
    rag_status = "ready" if chunk_count > 0 else "empty"

    return jsonify(
        {
            "success": True,
            "status": "healthy" if db_ok else "degraded",
            "api": "up",
            "database": "connected" if db_ok else "error",
            "gemini": "configured" if Config.GEMINI_API_KEY else "not_configured",
            "google_maps": "configured" if Config.GOOGLE_MAPS_API_KEY else "not_configured",
            "rag_index": rag_status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


@health_bp.route("/api/stats", methods=["GET"])
def stats():
    total_vessels = Vessel.query.count()
    total_events = TelemetryEvent.query.count()
    compliant = ComplianceDecision.query.filter_by(status="Compliant").count()
    violations = ComplianceDecision.query.filter_by(status="Violation").count()
    conflicts = ComplianceDecision.query.filter_by(status="Conflict").count()
    boundaries = Boundary.query.count()
    audits = AuditLog.query.count()

    return jsonify(
        {
            "success": True,
            "stats": {
                "total_vessels": total_vessels,
                "events_processed": total_events,
                "compliant": compliant,
                "violations": violations,
                "conflicts": conflicts,
                "boundaries": boundaries,
                "audit_logs": audits,
            },
        }
    )
