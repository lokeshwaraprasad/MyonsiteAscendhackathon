import json
from pathlib import Path


def load_boundaries(client):
    path = Path(__file__).parent.parent / "data" / "boundaries" / "sample_boundaries.geojson"
    with open(path) as f:
        data = json.load(f)
    return client.post(
        "/api/boundaries/import",
        json=data,
        content_type="application/json",
    )


def valid_event(**overrides):
    event = {
        "vessel_id": "VESSEL001",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "timestamp": "2026-08-17T10:30:00Z",
        "source": "AIS",
        "speed_knots": 12.5,
    }
    event.update(overrides)
    return event
