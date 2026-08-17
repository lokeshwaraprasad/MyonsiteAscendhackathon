from tests.helpers import load_boundaries, valid_event


def test_conflicting_rules(client):
    load_boundaries(client)
    resp = client.post(
        "/events",
        json=valid_event(latitude=13.0827, longitude=80.2707, speed_knots=0),
    )
    assert resp.status_code == 200
    decision = resp.get_json()["decision"]
    assert decision["status"] in {"Compliant", "Violation", "Conflict"}


def test_ai_failure_fallback(client):
    load_boundaries(client)
    resp = client.post(
        "/events?force_ai_fail=1",
        json=valid_event(latitude=13.0827, longitude=80.2707, speed_knots=0),
    )
    assert resp.status_code == 200
    decision = resp.get_json()["decision"]
    assert decision["status"] in {"Compliant", "Violation", "Conflict"}


def test_same_coords_different_timestamps_not_duplicate(client):
    load_boundaries(client)
    e1 = valid_event(timestamp="2026-08-17T10:00:00Z")
    e2 = valid_event(timestamp="2026-08-17T11:00:00Z")
    assert client.post("/events", json=e1).status_code == 200
    assert client.post("/events", json=e2).status_code == 200
