import pytest

from app import create_app
from models.database import db


class TestConfig:
    SECRET_KEY = "test-secret"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    GEMINI_API_KEY = ""
    GEMINI_MODEL = "gemini-2.0-flash"
    GOOGLE_MAPS_API_KEY = ""
    MAX_UPLOAD_MB = 10
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    SOURCE_PRIORITY = ["AIS", "satellite", "manual"]
    VALID_SOURCES = {"satellite", "AIS", "manual"}
    VALID_STATUSES = {"Compliant", "Violation", "Conflict"}
    VALID_RULE_TYPES = {
        "No Anchoring", "Permitted Transit", "No Fishing",
        "Restricted Zone", "Speed Limit", "Port Entry Required",
    }

    from pathlib import Path as _Path
    _BASE = _Path(__file__).resolve().parent.parent
    DATA_DIR = _BASE / "data"
    REGULATIONS_DIR = DATA_DIR / "regulations"
    BOUNDARIES_DIR = DATA_DIR / "boundaries"
    TELEMETRY_DIR = DATA_DIR / "telemetry"
    UPLOAD_DIR = _BASE / "uploads"
    OUTPUT_DIR = _BASE / "outputs"


@pytest.fixture
def app(tmp_path):
    TestConfig.SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"
    application = create_app(config_class=TestConfig)
    application.config["TESTING"] = True
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
