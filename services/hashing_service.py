import hashlib
import json
from typing import Any

from utils.canonical_json import canonical_json


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def compute_event_id(
    vessel_id: str,
    timestamp: str,
    source: str,
    latitude: float,
    longitude: float,
) -> str:
    raw = f"{vessel_id}{timestamp}{source}{latitude}{longitude}"
    return sha256_hex(raw)


def compute_decision_hash(payload: dict[str, Any]) -> str:
    normalized = {
        "event_id": payload.get("event_id"),
        "status": payload.get("status"),
        "reason": payload.get("reason"),
        "boundary_id": payload.get("boundary_id"),
        "evidence": payload.get("evidence") or [],
    }
    return sha256_hex(canonical_json(normalized))


def compute_input_hash(payload: dict[str, Any]) -> str:
    return sha256_hex(canonical_json(payload))


def file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()
