import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///maritime.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

    DATA_DIR = BASE_DIR / "data"
    REGULATIONS_DIR = DATA_DIR / "regulations"
    BOUNDARIES_DIR = DATA_DIR / "boundaries"
    TELEMETRY_DIR = DATA_DIR / "telemetry"
    UPLOAD_DIR = BASE_DIR / "uploads"
    OUTPUT_DIR = BASE_DIR / "outputs"

    SOURCE_PRIORITY = [
        s.strip()
        for s in os.getenv("SOURCE_PRIORITY", "AIS,satellite,manual").split(",")
        if s.strip()
    ]

    VALID_SOURCES = {"satellite", "AIS", "manual"}
    VALID_STATUSES = {"Compliant", "Violation", "Conflict"}
    VALID_RULE_TYPES = {
        "No Anchoring",
        "Permitted Transit",
        "No Fishing",
        "Restricted Zone",
        "Speed Limit",
        "Port Entry Required",
    }
