from flask import Blueprint, jsonify, request

from services.replay_service import ReplayService
from utils.validators import error_response, parse_timestamp, validate_event_payload

replay_bp = Blueprint("replay", __name__)
replay_service = ReplayService()


@replay_bp.route("/events/replay", methods=["POST"])
def replay_events():
    data = request.get_json(silent=True)
    if not data or "events" not in data:
        body, status = error_response("INVALID_REPLAY", "Replay payload must include events array")
        return jsonify(body), status

    replay_ts = data.get("replay_timestamp")
    if not replay_ts:
        body, status = error_response("INVALID_REPLAY", "replay_timestamp is required")
        return jsonify(body), status

    try:
        parse_timestamp(replay_ts)
    except Exception:
        body, status = error_response("INVALID_REPLAY", "replay_timestamp must be valid ISO 8601")
        return jsonify(body), status

    validated_events = []
    for ev in data["events"]:
        payload, err = validate_event_payload(ev)
        if err:
            body, status = error_response("INVALID_EVENT", err)
            return jsonify(body), status
        validated_events.append(payload.model_dump())

    result = replay_service.run_replay(replay_ts, validated_events)
    return jsonify(result), 200
