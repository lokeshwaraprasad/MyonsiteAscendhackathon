from tests.helpers import load_boundaries, valid_event


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True


def test_valid_event(client):
    load_boundaries(client)
    resp = client.post("/events", json=valid_event())
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "accepted"
    assert "event_id" in data
    assert data["decision"]["status"] in {"Compliant", "Violation", "Conflict"}


def test_malformed_event(client):
    resp = client.post("/events", json={"vessel_id": "X"})
    assert resp.status_code == 400
    assert resp.get_json()["success"] is False


def test_invalid_latitude(client):
    resp = client.post("/events", json=valid_event(latitude=95))
    assert resp.status_code == 400


def test_invalid_longitude(client):
    resp = client.post("/events", json=valid_event(longitude=200))
    assert resp.status_code == 400


def test_invalid_timestamp(client):
    resp = client.post("/events", json=valid_event(timestamp="not-a-date"))
    assert resp.status_code == 400


def test_invalid_source(client):
    resp = client.post("/events", json=valid_event(source="radar"))
    assert resp.status_code == 400
