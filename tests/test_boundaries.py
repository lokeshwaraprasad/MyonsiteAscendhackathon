from tests.helpers import load_boundaries, valid_event


def test_overlapping_boundaries(client):
    load_boundaries(client)
    resp = client.post("/events", json=valid_event(latitude=13.0827, longitude=80.2707))
    assert resp.status_code == 200
    matches = resp.get_json().get("boundary_matches", [])
    ids = {m["boundary_id"] for m in matches}
    assert "PORT_001" in ids
    assert "REGIONAL_001" in ids


def test_expired_boundary_ignored(client):
    load_boundaries(client)
    resp = client.post("/events", json=valid_event())
    matches = resp.get_json().get("boundary_matches", [])
    ids = {m["boundary_id"] for m in matches}
    assert "EXPIRED_001" not in ids


def test_future_boundary_ignored(client):
    load_boundaries(client)
    resp = client.post("/events", json=valid_event())
    matches = resp.get_json().get("boundary_matches", [])
    ids = {m["boundary_id"] for m in matches}
    assert "FUTURE_001" not in ids
