from tests.helpers import load_boundaries, valid_event


def test_deterministic_replay(client):
    load_boundaries(client)
    payload = {
        "replay_timestamp": "2026-08-17T12:00:00Z",
        "events": [
            valid_event(timestamp="2026-08-17T10:00:00Z"),
        ],
    }
    r1 = client.post("/events/replay", json=payload)
    r2 = client.post("/events/replay", json=payload)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.get_json()["output_hash"] == r2.get_json()["output_hash"]


def test_replay_does_not_modify_production(client):
    load_boundaries(client)
    client.post("/events", json=valid_event(vessel_id="VESSEL999"))
    from models.telemetry import TelemetryEvent

    before = TelemetryEvent.query.count()
    payload = {
        "replay_timestamp": "2026-08-17T12:00:00Z",
        "events": [valid_event(vessel_id="VESSEL888", timestamp="2026-08-17T09:00:00Z")],
    }
    client.post("/events/replay", json=payload)
    after = TelemetryEvent.query.count()
    assert before == after
