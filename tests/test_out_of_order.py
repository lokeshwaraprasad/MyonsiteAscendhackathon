from tests.helpers import load_boundaries, valid_event


def test_out_of_order_events(client):
    load_boundaries(client)
    events = [
        valid_event(timestamp="2026-08-17T10:00:00Z", vessel_id="VESSEL001"),
        valid_event(timestamp="2026-08-17T10:05:00Z", vessel_id="VESSEL001", latitude=13.083),
        valid_event(timestamp="2026-08-17T10:02:00Z", vessel_id="VESSEL001", latitude=13.082),
    ]
    for e in events:
        client.post("/events", json=e)

    from models.telemetry import TelemetryEvent

    stored = (
        TelemetryEvent.query.filter_by(vessel_id="VESSEL001")
        .order_by(TelemetryEvent.timestamp)
        .all()
    )
    timestamps = [e.timestamp for e in stored]
    assert timestamps == sorted(timestamps)
