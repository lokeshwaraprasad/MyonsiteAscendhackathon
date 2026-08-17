from tests.helpers import load_boundaries, valid_event


def test_regulation_ingest(client, app):
    from scripts.generate_fixtures import main as gen

    gen()
    resp = client.post("/api/regulations/ingest")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert len(data["results"]) >= 3


def test_audit_generated(client):
    load_boundaries(client)
    resp = client.post("/events", json=valid_event())
    event_id = resp.get_json()["event_id"]
    audit = client.get(f"/api/audit/{event_id}")
    assert audit.status_code == 200
    assert audit.get_json()["audit"]["event_id"] == event_id
