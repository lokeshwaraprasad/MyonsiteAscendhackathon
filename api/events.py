import logging

from flask import Blueprint, jsonify, request

from services.event_processor import EventProcessor
from utils.validators import error_response, validate_event_payload

logger = logging.getLogger(__name__)

events_bp = Blueprint("events", __name__)
processor = EventProcessor()


@events_bp.route("/events", methods=["POST"])
def post_event():
    data = request.get_json(silent=True)
    if not data:
        body, status = error_response("INVALID_EVENT", "Request body must be valid JSON")
        return jsonify(body), status

    payload, err = validate_event_payload(data)
    if err:
        body, status = error_response("INVALID_EVENT", err)
        return jsonify(body), status

    force_ai_fail = request.args.get("force_ai_fail") == "1"
    result = processor.process_event(payload.model_dump(), force_ai_fail=force_ai_fail)

    if result.get("duplicate"):
        return jsonify(
            {
                "success": False,
                "error": {
                    "code": "DUPLICATE_EVENT",
                    "message": "Duplicate event exists with same vessel_id, timestamp, and source",
                    "event_id": result["event_id"],
                },
            }
        ), 409

    logger.info("Event accepted: %s", result["event_id"])
    return jsonify(
        {
            "status": "accepted",
            "event_id": result["event_id"],
            "decision": result["decision"],
            "boundary_matches": result.get("boundary_matches", []),
        }
    ), 200
