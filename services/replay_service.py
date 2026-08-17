import logging
from datetime import datetime
from typing import Any

from services.boundary_resolver import BoundaryResolver
from services.conflict_resolver import ConflictResolver
from services.event_processor import EventProcessor
from services.hashing_service import compute_input_hash, sha256_hex
from utils.canonical_json import canonical_json
from utils.validators import parse_timestamp

logger = logging.getLogger(__name__)


class ReplayService:
    def __init__(self):
        self.processor = EventProcessor(
            boundary_resolver=BoundaryResolver(),
            conflict_resolver=ConflictResolver(),
            persist=False,
        )

    def run_replay(self, replay_timestamp: str, events: list[dict[str, Any]]) -> dict[str, Any]:
        sorted_events = self.processor.sort_events(events)
        canonical_input = {
            "replay_timestamp": replay_timestamp,
            "events": sorted_events,
        }
        input_hash = compute_input_hash(canonical_input)

        decisions = []
        for event in sorted_events:
            result = self.processor.process_event(event)
            decisions.append(
                {
                    "event_id": result["event_id"],
                    "decision": result["decision"],
                    "boundary_matches": result.get("boundary_matches", []),
                }
            )

        output_payload = {"decisions": decisions}
        output_hash = sha256_hex(canonical_json(output_payload))

        replay_id = sha256_hex(input_hash + output_hash)[:32]

        # Persist replay run record
        try:
            from models.database import db
            from models.replay import ReplayRun

            run = ReplayRun(
                replay_id=replay_id,
                replay_timestamp=parse_timestamp(replay_timestamp),
                input_hash=input_hash,
                output_hash=output_hash,
                result_payload=output_payload,
            )
            db.session.add(run)
            db.session.commit()
        except Exception as exc:
            logger.warning("Could not persist replay run: %s", exc)

        logger.info(
            "Replay completed: %s input=%s output=%s",
            replay_id,
            input_hash[:12],
            output_hash[:12],
        )
        return {
            "replay_id": replay_id,
            "input_hash": input_hash,
            "output_hash": output_hash,
            "decisions": decisions,
            "deterministic": True,
        }
