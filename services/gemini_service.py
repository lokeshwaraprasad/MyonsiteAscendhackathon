import json
import logging
from typing import Any

from config import Config
from models.ai_cache import AIDecisionCache
from models.database import db
from services.hashing_service import compute_input_hash
from utils.canonical_json import canonical_json

logger = logging.getLogger(__name__)

ALLOWED_STATUSES = {"Compliant", "Violation", "Conflict"}


class AIConflictResolver:
    def __init__(self, model: str | None = None):
        self.model = model or Config.GEMINI_MODEL
        self._client = None

    def _get_client(self):
        if not Config.GEMINI_API_KEY:
            return None
        if self._client is None:
            try:
                from google import genai
                from google.genai.types import HttpOptions
                self._client = genai.Client(
                    api_key=Config.GEMINI_API_KEY,
                    http_options=HttpOptions(timeout=20000),  # 20 second timeout
                )
            except Exception as exc:
                logger.error("Failed to create Gemini client: %s", exc)
                return None
        return self._client

    def build_canonical_input(
        self,
        vessel_id: str,
        latitude: float,
        longitude: float,
        timestamp: str,
        source: str,
        speed_knots: float | None,
        matches: list[dict[str, Any]],
        clauses: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "vessel_id": vessel_id,
            "latitude": latitude,
            "longitude": longitude,
            "timestamp": timestamp,
            "source": source,
            "speed_knots": speed_knots,
            "boundaries": sorted(
                [
                    {
                        "boundary_id": m["boundary_id"],
                        "jurisdiction": m["jurisdiction"],
                        "rule_type": m["rule_type"],
                        "priority": m["priority"],
                        "valid_from": m.get("valid_from"),
                        "valid_to": m.get("valid_to"),
                    }
                    for m in matches
                ],
                key=lambda x: x["boundary_id"],
            ),
            "clauses": sorted(
                [
                    {
                        "document": c.get("document"),
                        "page": c.get("page"),
                        "chunk_index": c.get("chunk_index"),
                        "text": c.get("text"),
                        "jurisdiction": c.get("jurisdiction"),
                    }
                    for c in clauses
                ],
                key=lambda x: (x.get("document") or "", x.get("chunk_index") or 0),
            ),
        }

    def validate_response(self, data: dict[str, Any], match_ids: set[str]) -> tuple[bool, str | None]:
        status = data.get("status")
        if status not in ALLOWED_STATUSES:
            return False, f"Invalid status: {status!r}. Must be one of {ALLOWED_STATUSES}"
        boundary_id = data.get("boundary_id")
        if boundary_id is not None and boundary_id not in match_ids:
            return False, f"boundary_id {boundary_id!r} not in considered boundaries"
        if not data.get("reason"):
            return False, "Missing reason"
        return True, None

    def normalize_response(self, data: dict[str, Any]) -> dict[str, Any]:
        evidence = data.get("evidence") or []
        normalized_evidence = []
        for item in evidence:
            if isinstance(item, dict):
                normalized_evidence.append(
                    {
                        "document": item.get("document"),
                        "page": item.get("page"),
                        "clause": item.get("clause") or item.get("text", ""),
                    }
                )
        return {
            "status": data["status"],
            "reason": data["reason"],
            "boundary_id": data.get("boundary_id"),
            "evidence": normalized_evidence,
            "precedence_rule": data.get("precedence_rule"),
            "confidence": data.get("confidence"),
        }

    def resolve(
        self,
        vessel_id: str,
        latitude: float,
        longitude: float,
        timestamp: str,
        source: str,
        speed_knots: float | None,
        matches: list[dict[str, Any]],
        clauses: list[dict[str, Any]],
        force_fail: bool = False,
    ) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        canonical = self.build_canonical_input(
            vessel_id, latitude, longitude, timestamp, source, speed_knots, matches, clauses
        )
        input_hash = compute_input_hash(canonical)
        match_ids = {m["boundary_id"] for m in matches}

        trace: dict[str, Any] = {
            "input_hash": input_hash,
            "gemini_used": False,
            "model": self.model,
            "retrieved_clauses": clauses,
            "boundaries_considered": matches,
        }

        # Check cache first for determinism
        cached = db.session.get(AIDecisionCache, input_hash)
        if cached:
            logger.info("AI cache hit for hash %s", input_hash[:12])
            result = self.normalize_response(cached.response_json)
            trace["gemini_used"] = True
            trace["cached"] = True
            trace["precedence_logic"] = result.get("precedence_rule")
            return result, trace

        if force_fail or not Config.GEMINI_API_KEY:
            trace["gemini_used"] = False
            trace["fallback"] = "missing_api_key_or_forced_failure"
            return None, trace

        client = self._get_client()
        if client is None:
            trace["fallback"] = "client_unavailable"
            return None, trace

        prompt = self._build_prompt(canonical)
        try:
            from google.genai import types as genai_types
            from google.genai.types import HttpOptions

            response = client.models.generate_content(
                model=self.model if self.model.startswith("models/") else f"models/{self.model}",
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    temperature=0,
                    response_mime_type="application/json",
                ),
            )
            raw_text = response.text or "{}"
            # Strip markdown code fences if present
            raw_text = raw_text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```", 2)[-1] if raw_text.count("```") >= 2 else raw_text
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
                raw_text = raw_text.rstrip("`").strip()

            data = json.loads(raw_text)
            valid, err = self.validate_response(data, match_ids)
            if not valid:
                logger.warning("Gemini response validation failed: %s", err)
                trace["validation_error"] = err
                return None, trace

            result = self.normalize_response(data)
            cache_entry = AIDecisionCache(
                input_hash=input_hash,
                response_json=result,
                model=self.model,
            )
            db.session.add(cache_entry)
            db.session.commit()

            trace["gemini_used"] = True
            trace["precedence_logic"] = result.get("precedence_rule")
            logger.info("Gemini conflict resolution succeeded with model %s", self.model)
            return result, trace

        except Exception as exc:
            logger.exception("Gemini request failed: %s", exc)
            trace["error"] = str(exc)
            return None, trace

    def _build_prompt(self, canonical: dict[str, Any]) -> str:
        return f"""You are a maritime regulatory compliance AI assistant. Analyze the overlapping maritime boundaries and determine regulatory precedence using the retrieved regulatory clauses.

Return ONLY valid JSON — no markdown, no code fences, no explanation outside JSON.

Required JSON schema:
{{
  "status": "Compliant" or "Violation" or "Conflict",
  "reason": "clear explanation string",
  "boundary_id": "one of the provided boundary_ids or null",
  "evidence": [{{"document": "filename", "page": number_or_null, "clause": "relevant text"}}],
  "precedence_rule": "explanation of which regulation takes precedence and why",
  "confidence": 0.0 to 1.0
}}

Rules:
- status MUST be exactly one of: Compliant, Violation, Conflict (case-sensitive)
- Port Authority regulations generally take precedence within port jurisdiction
- Use the retrieved clauses as evidence for your decision
- boundary_id must be one of the provided boundary IDs or null
- If in genuine doubt, set status to Conflict

Vessel telemetry and boundary context:
{canonical_json(canonical)}
"""
