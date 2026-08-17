import logging
from typing import Any

from services.gemini_service import AIConflictResolver
from services.geospatial_engine import BoundaryResolutionEngine
from services.rag_service import RAGService

logger = logging.getLogger(__name__)


class ConflictResolver:
    def __init__(
        self,
        engine: BoundaryResolutionEngine | None = None,
        rag: RAGService | None = None,
        ai: AIConflictResolver | None = None,
    ):
        self.engine = engine or BoundaryResolutionEngine()
        self.rag = rag or RAGService()
        self.ai = ai or AIConflictResolver()

    def resolve(
        self,
        vessel_id: str,
        latitude: float,
        longitude: float,
        timestamp: str,
        source: str,
        speed_knots: float | None,
        boundary_result: dict[str, Any],
        force_ai_fail: bool = False,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        matches = boundary_result["matches"]
        conflict = boundary_result["conflict"]
        deterministic = boundary_result.get("deterministic_decision")

        ai_trace: dict[str, Any] = {
            "retrieved_documents": [],
            "retrieved_clauses": [],
            "boundaries_considered": matches,
            "gemini_used": False,
        }

        if deterministic and not conflict:
            ai_trace["precedence_logic"] = "Single boundary or non-conflicting rules — deterministic geospatial resolution."
            return deterministic, ai_trace

        if not matches:
            decision = {
                "status": "Compliant",
                "reason": "Vessel is outside all active maritime boundaries.",
                "boundary_id": None,
                "evidence": [],
            }
            ai_trace["precedence_logic"] = "No boundaries matched."
            return decision, ai_trace

        if not conflict:
            top = boundary_result["sorted_matches"][0]
            status = self.engine.rule_based_status(top, speed_knots)
            decision = {
                "status": status,
                "reason": f"Non-conflicting boundary '{top['name']}' with rule '{top['rule_type']}'.",
                "boundary_id": top["boundary_id"],
                "evidence": [],
            }
            ai_trace["precedence_logic"] = "Deterministic precedence — no regulatory conflict."
            return decision, ai_trace

        query = self.rag.build_query_from_context(matches, conflict=True)
        jurisdictions = list({m["jurisdiction"] for m in matches})
        clauses = []
        for jur in sorted(jurisdictions):
            clauses.extend(self.rag.retrieve(query, top_k=3, jurisdiction=jur))
        if not clauses:
            clauses = self.rag.retrieve(query, top_k=5)

        ai_trace["retrieved_clauses"] = clauses
        ai_trace["retrieved_documents"] = sorted({c.get("document") for c in clauses if c.get("document")})

        ai_result, ai_meta = self.ai.resolve(
            vessel_id=vessel_id,
            latitude=latitude,
            longitude=longitude,
            timestamp=timestamp,
            source=source,
            speed_knots=speed_knots,
            matches=matches,
            clauses=clauses,
            force_fail=force_ai_fail,
        )
        ai_trace.update(ai_meta)

        if ai_result:
            return ai_result, ai_trace

        fallback = self._deterministic_fallback(matches, speed_knots, clauses)
        ai_trace["precedence_logic"] = fallback.get("precedence_rule", "Deterministic fallback after AI failure")
        ai_trace["fallback"] = True
        return fallback, ai_trace

    def _deterministic_fallback(
        self,
        matches: list[dict[str, Any]],
        speed_knots: float | None,
        clauses: list[dict[str, Any]],
    ) -> dict[str, Any]:
        sorted_matches = self.engine.sort_by_precedence(matches)
        top = sorted_matches[0]
        rule_types = {m["rule_type"] for m in matches}

        if "Permitted Transit" in rule_types and "No Anchoring" in rule_types:
            port_match = next((m for m in sorted_matches if m["jurisdiction"] == "Port Authority"), top)
            status = self.engine.rule_based_status(port_match, speed_knots)
            evidence = [
                {
                    "document": c.get("document"),
                    "page": c.get("page"),
                    "clause": c.get("text", "")[:200],
                }
                for c in clauses[:2]
            ]
            if status == "Violation":
                return {
                    "status": "Violation",
                    "reason": f"Deterministic fallback: Port Authority rule '{port_match['rule_type']}' takes precedence.",
                    "boundary_id": port_match["boundary_id"],
                    "evidence": evidence,
                    "precedence_rule": "Port Authority jurisdiction precedence (deterministic fallback)",
                }
            return {
                "status": "Conflict",
                "reason": "Conflicting boundaries detected; AI unavailable and deterministic precedence inconclusive.",
                "boundary_id": None,
                "evidence": evidence,
                "precedence_rule": "Unresolved conflict — fallback to Conflict status",
            }

        status = self.engine.rule_based_status(top, speed_knots)
        if len(rule_types) > 1 and status != "Conflict":
            return {
                "status": "Conflict",
                "reason": "Multiple conflicting rules; could not resolve precedence safely.",
                "boundary_id": None,
                "evidence": [],
                "precedence_rule": "Safe fallback to Conflict",
            }

        return {
            "status": status,
            "reason": f"Deterministic fallback applied to boundary '{top['name']}'.",
            "boundary_id": top["boundary_id"],
            "evidence": [],
            "precedence_rule": "Jurisdiction and specificity ordering",
        }
