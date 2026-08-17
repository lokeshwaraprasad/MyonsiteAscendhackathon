import json
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from config import Config


class EventPayload(BaseModel):
    vessel_id: str = Field(..., min_length=1)
    latitude: float
    longitude: float
    timestamp: str
    source: str
    speed_knots: float | None = None

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if v < -90 or v > 90:
            raise ValueError("Latitude must be between -90 and 90")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if v < -180 or v > 180:
            raise ValueError("Longitude must be between -180 and 180")
        return v

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        if v not in Config.VALID_SOURCES:
            raise ValueError(f"source must be one of: {', '.join(sorted(Config.VALID_SOURCES))}")
        return v

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, v: str) -> str:
        try:
            if v.endswith("Z"):
                datetime.fromisoformat(v.replace("Z", "+00:00"))
            else:
                datetime.fromisoformat(v)
        except ValueError as exc:
            raise ValueError("timestamp must be valid ISO 8601") from exc
        return v


def parse_timestamp(ts: str) -> datetime:
    if ts.endswith("Z"):
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None:
        from datetime import timezone

        return dt.replace(tzinfo=timezone.utc)
    return dt


def validate_event_payload(data: dict[str, Any]) -> tuple[EventPayload | None, str | None]:
    try:
        payload = EventPayload(**data)
        return payload, None
    except Exception as exc:
        return None, str(exc)


def error_response(code: str, message: str, status: int = 400):
    return {"success": False, "error": {"code": code, "message": message}}, status
