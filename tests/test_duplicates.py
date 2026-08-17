from tests.helpers import load_boundaries, valid_event


def test_duplicate_event(client):
    load_boundaries(client)
    event = valid_event()
    r1 = client.post("/events", json=event)
    assert r1.status_code == 200
    r2 = client.post("/events", json=event)
    assert r2.status_code == 409
    assert r2.get_json()["error"]["code"] == "DUPLICATE_EVENT"
