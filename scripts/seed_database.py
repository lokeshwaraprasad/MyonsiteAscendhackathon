"""Seed database with sample vessels, boundaries, telemetry, and regulations."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app
from config import Config
from models.boundary import Boundary
from models.boundary_rule import BoundaryRule
from models.database import db
from models.vessel import Vessel
from scripts.generate_fixtures import main as generate_pdfs
from services.event_processor import EventProcessor
from services.regulation_ingestion import RegulationIngestionService
from utils.validators import parse_timestamp


VESSELS = [
    {"vessel_id": f"VESSEL{i:03d}", "name": f"Demo Vessel {i}", "vessel_type": "Cargo", "flag": "IN"}
    for i in range(1, 11)
]

TELEMETRY = [
    {"vessel_id": "VESSEL001", "latitude": 13.0827, "longitude": 80.2707, "timestamp": "2026-08-17T10:00:00Z", "source": "AIS", "speed_knots": 12.0},
    {"vessel_id": "VESSEL001", "latitude": 13.0830, "longitude": 80.2710, "timestamp": "2026-08-17T10:05:00Z", "source": "AIS", "speed_knots": 11.0},
    {"vessel_id": "VESSEL001", "latitude": 13.0820, "longitude": 80.2700, "timestamp": "2026-08-17T10:02:00Z", "source": "satellite", "speed_knots": 10.5},
    {"vessel_id": "VESSEL002", "latitude": 13.0200, "longitude": 80.2200, "timestamp": "2026-08-17T09:30:00Z", "source": "AIS", "speed_knots": 8.0},
    {"vessel_id": "VESSEL003", "latitude": 13.0850, "longitude": 80.2750, "timestamp": "2026-08-17T10:15:00Z", "source": "manual", "speed_knots": 5.0},
    {"vessel_id": "VESSEL004", "latitude": 13.0500, "longitude": 80.2000, "timestamp": "2026-08-17T08:00:00Z", "source": "satellite", "speed_knots": 14.0},
    {"vessel_id": "VESSEL005", "latitude": 13.0827, "longitude": 80.2707, "timestamp": "2026-08-17T11:00:00Z", "source": "AIS", "speed_knots": 0.0},
    {"vessel_id": "VESSEL006", "latitude": 13.1000, "longitude": 80.3000, "timestamp": "2026-08-17T07:00:00Z", "source": "AIS", "speed_knots": 16.0},
    {"vessel_id": "VESSEL007", "latitude": 13.0750, "longitude": 80.2650, "timestamp": "2026-08-17T10:30:00Z", "source": "satellite", "speed_knots": 9.0},
    {"vessel_id": "VESSEL008", "latitude": 13.0300, "longitude": 80.2300, "timestamp": "2026-08-17T06:00:00Z", "source": "manual", "speed_knots": 7.0},
]


def load_boundaries(app):
    geojson_path = Config.BOUNDARIES_DIR / "sample_boundaries.geojson"
    with open(geojson_path) as f:
        data = json.load(f)

    for feature in data["features"]:
        props = feature["properties"]
        boundary_id = props["boundary_id"]
        boundary = db.session.get(Boundary, boundary_id)
        if not boundary:
            boundary = Boundary(boundary_id=boundary_id)
            db.session.add(boundary)
        boundary.name = props["name"]
        boundary.jurisdiction = props["jurisdiction"]
        boundary.geometry = json.dumps(feature["geometry"])
        boundary.priority = props["priority"]
        boundary.source = props["source"]
        boundary.rule_type = props["rule_type"]
        boundary.rule_description = props["rule_description"]
        if props.get("valid_from"):
            boundary.valid_from = parse_timestamp(props["valid_from"])
        if props.get("valid_to"):
            boundary.valid_to = parse_timestamp(props["valid_to"])

        if not BoundaryRule.query.filter_by(boundary_id=boundary_id).first():
            db.session.add(
                BoundaryRule(
                    boundary_id=boundary_id,
                    rule_type=props["rule_type"],
                    rule_description=props["rule_description"],
                    precedence_weight=props["priority"],
                )
            )
    db.session.commit()
    print(f"Loaded {len(data['features'])} boundaries")


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        for v in VESSELS:
            db.session.add(Vessel(**v))
        db.session.commit()
        print(f"Seeded {len(VESSELS)} vessels")

        load_boundaries(app)

        generate_pdfs()
        ingestion = RegulationIngestionService()
        results = ingestion.ingest_directory(Config.REGULATIONS_DIR)
        print(f"Ingested {len(results)} regulatory documents")

        processor = EventProcessor()
        sorted_events = processor.sort_events(TELEMETRY)
        for event in sorted_events:
            result = processor.process_event(event, force_ai_fail=True)  # use deterministic fallback for speed
            print(f"Processed {result['event_id'][:12]}... -> {result['decision']['status']}")

        print("\nSeed complete! Run: python app.py")


if __name__ == "__main__":
    seed()
