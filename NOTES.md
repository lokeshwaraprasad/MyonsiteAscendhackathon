# 📓 Developer Notes — Maritime AI Compliance System

> Detailed implementation notes, design decisions, troubleshooting guide, and API examples.
> Keep this file alongside README.md for full project understanding.

---

## Table of Contents

1. [Environment Setup](#1-environment-setup)
2. [Running the Application](#2-running-the-application)
3. [API Quick Reference with curl Examples](#3-api-quick-reference-with-curl-examples)
4. [Decision Pipeline — Step by Step](#4-decision-pipeline--step-by-step)
5. [Gemini AI Integration Notes](#5-gemini-ai-integration-notes)
6. [RAG System Notes](#6-rag-system-notes)
7. [Geospatial Engine Notes](#7-geospatial-engine-notes)
8. [Determinism & Replay Guarantee](#8-determinism--replay-guarantee)
9. [Database Notes](#9-database-notes)
10. [Frontend & Google Maps](#10-frontend--google-maps)
11. [Testing Guide](#11-testing-guide)
12. [Troubleshooting](#12-troubleshooting)
13. [Edge Cases Explained](#13-edge-cases-explained)
14. [Configuration Reference](#14-configuration-reference)

---

## 1. Environment Setup

### Prerequisites

- Python 3.11 or higher
- pip

### Installation

```bash
# Create isolated environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (macOS/Linux)
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
```

### Key dependencies and their roles

| Package | Version | Purpose |
|---------|---------|---------|
| `flask` | ≥3.0 | HTTP server and routing |
| `flask-sqlalchemy` | ≥3.1 | ORM integration |
| `sqlalchemy` | ≥2.0 | Database ORM (modern API) |
| `pydantic` | ≥2.0 | Request validation |
| `shapely` | ≥2.0 | Point-in-polygon geometry |
| `geopandas` | ≥0.14 | Geospatial utilities |
| `google-genai` | latest | Gemini AI SDK (new SDK) |
| `google-generativeai` | ≥0.8 | Legacy fallback (installed but SDK migrated) |
| `pypdf` | ≥4.0 | PDF text extraction |
| `reportlab` | ≥4.0 | Sample PDF generation |
| `scikit-learn` | ≥1.4 | TF-IDF vectorization |
| `numpy` | ≥1.26 | Numerical support |
| `python-dotenv` | ≥1.0 | `.env` loading |
| `pytest` | ≥8.0 | Test runner |
| `pytest-flask` | ≥1.3 | Flask test client |

---

## 2. Running the Application

### Full workflow from scratch

```bash
# Step 1: Configure environment
copy .env.example .env         # Windows
cp .env.example .env           # macOS/Linux
# Edit .env with your API keys

# Step 2: Seed database (creates tables + loads demo data)
python scripts/seed_database.py

# Step 3: Start Flask server
python app.py
# Server starts at http://127.0.0.1:5000

# Step 4: Open dashboard
# Navigate to http://127.0.0.1:5000 in browser
```

### Ingest additional regulatory PDFs

```bash
# Auto-ingest all PDFs from data/regulations/
python scripts/ingest_regulations.py

# Or via API
curl -X POST http://127.0.0.1:5000/api/regulations/ingest
```

### Run deterministic replay from CLI

```bash
python scripts/replay_events.py --file data/telemetry/replay_case.json
```

Expected output:
```
Replay ID:      a1b2c3d4e5f6...
Input Hash:     7f8a9b0c1d2e...
Output Hash:    3a4b5c6d7e8f...
Decision Count: 5
Deterministic:  YES
```

### Re-seed from scratch

```bash
# Remove old database and reseed
del maritime.db                  # Windows
rm maritime.db                   # macOS/Linux
python scripts/seed_database.py
```

---

## 3. API Quick Reference with curl Examples

### POST /events — Submit telemetry

```bash
curl -X POST http://127.0.0.1:5000/events \
  -H "Content-Type: application/json" \
  -d '{
    "vessel_id": "VESSEL001",
    "latitude": 13.0827,
    "longitude": 80.2707,
    "timestamp": "2026-08-17T10:30:00Z",
    "source": "AIS",
    "speed_knots": 12.5
  }'
```

**200 Response:**
```json
{
  "status": "accepted",
  "event_id": "abc123...",
  "decision": {
    "status": "Violation",
    "reason": "Port Authority No Anchoring rule applies...",
    "boundary_id": "PORT_001",
    "evidence": [{"document": "port_regulations.pdf", "page": 1, "clause": "..."}],
    "decision_hash": "def456...",
    "confidence": 0.95
  },
  "boundary_matches": [...]
}
```

**409 Response (duplicate):**
```json
{
  "success": false,
  "error": {
    "code": "DUPLICATE_EVENT",
    "message": "Duplicate event exists with same vessel_id, timestamp, and source",
    "event_id": "abc123..."
  }
}
```

**400 Response (validation error):**
```json
{
  "success": false,
  "error": {
    "code": "INVALID_EVENT",
    "message": "Latitude must be between -90 and 90"
  }
}
```

---

### POST /events/replay — Deterministic replay

```bash
curl -X POST http://127.0.0.1:5000/events/replay \
  -H "Content-Type: application/json" \
  -d '{
    "replay_timestamp": "2026-08-17T12:00:00Z",
    "events": [
      {
        "vessel_id": "VESSEL001",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "timestamp": "2026-08-17T10:00:00Z",
        "source": "AIS",
        "speed_knots": 12
      },
      {
        "vessel_id": "VESSEL001",
        "latitude": 13.0820,
        "longitude": 80.2700,
        "timestamp": "2026-08-17T10:02:00Z",
        "source": "satellite",
        "speed_knots": 10.5
      }
    ]
  }'
```

**Response:**
```json
{
  "replay_id": "a1b2c3...",
  "input_hash": "7f8a9b...",
  "output_hash": "3a4b5c...",
  "decisions": [...],
  "deterministic": true
}
```

---

### GET /api/health

```bash
curl http://127.0.0.1:5000/api/health
```

```json
{
  "success": true,
  "status": "healthy",
  "api": "up",
  "database": "connected",
  "gemini": "configured",
  "google_maps": "configured",
  "rag_index": "ready",
  "timestamp": "2026-08-17T15:00:00Z"
}
```

---

### GET /api/stats

```bash
curl http://127.0.0.1:5000/api/stats
```

```json
{
  "success": true,
  "stats": {
    "total_vessels": 10,
    "events_processed": 11,
    "compliant": 2,
    "violations": 8,
    "conflicts": 1,
    "boundaries": 6,
    "audit_logs": 11
  }
}
```

---

### GET /api/vessels

```bash
# List all vessels
curl http://127.0.0.1:5000/api/vessels

# Get specific vessel
curl http://127.0.0.1:5000/api/vessels/VESSEL001

# Get vessel history
curl http://127.0.0.1:5000/api/vessels/VESSEL001/history
```

---

### GET /api/boundaries

```bash
# List all boundaries
curl http://127.0.0.1:5000/api/boundaries

# Get specific boundary
curl http://127.0.0.1:5000/api/boundaries/PORT_001

# Import GeoJSON
curl -X POST http://127.0.0.1:5000/api/boundaries/import \
  -H "Content-Type: application/json" \
  -d @data/boundaries/sample_boundaries.geojson
```

---

### GET /api/decisions & /api/audit

```bash
# List all decisions (most recent first)
curl http://127.0.0.1:5000/api/decisions

# Get specific decision
curl http://127.0.0.1:5000/api/decisions/1

# Get audit trail for an event
EVENT_ID="77f88936d22ab61e781c6a3a0c4735ebad614b7cd359de2d6e2192f0bd37086f"
curl http://127.0.0.1:5000/api/audit/$EVENT_ID
```

**Audit response:**
```json
{
  "success": true,
  "audit": {
    "event_id": "77f88936...",
    "decision_time": "2026-08-17T15:00:00Z",
    "input_events": [{...}],
    "resolved_status": "Violation",
    "reason": "...",
    "ai_decision_trace": {
      "retrieved_clauses": [...],
      "boundaries_considered": [...],
      "gemini_used": true,
      "model": "gemini-3.6-flash",
      "input_hash": "...",
      "decision_hash": "...",
      "cached": false
    },
    "decision_hash": "..."
  }
}
```

---

### POST /api/regulations/ingest

```bash
# Ingest all PDFs from data/regulations/ directory
curl -X POST http://127.0.0.1:5000/api/regulations/ingest

# Upload a specific PDF with metadata
curl -X POST http://127.0.0.1:5000/api/regulations/ingest \
  -F "file=@/path/to/my_regulation.pdf" \
  -F "jurisdiction=Port Authority" \
  -F "title=Port Authority Safety Code 2026"

# Rebuild RAG index after manual DB changes
curl -X POST http://127.0.0.1:5000/api/regulations/reindex
```

---

## 4. Decision Pipeline — Step by Step

```
1. HTTP POST /events arrives
   │
   ▼
2. Pydantic validates:
   - vessel_id (non-empty string)
   - latitude (-90 to 90)
   - longitude (-180 to 180)
   - timestamp (ISO 8601)
   - source (AIS | satellite | manual)
   - speed_knots (optional float)
   │
   ▼
3. Compute event_id:
   SHA256(vessel_id + timestamp + source + latitude + longitude)
   │
   ▼
4. Check TelemetryEvent table:
   - If event_id exists → return 409 DUPLICATE_EVENT
   - Otherwise continue
   │
   ▼
5. Parse timestamp (UTC-aware)
   │
   ▼
6. BoundaryResolutionEngine.find_active_boundaries(lat, lon, ts):
   - Iterates all Boundary rows
   - For each: check valid_from <= ts <= valid_to (UTC-normalised)
   - Parse GeoJSON geometry → Shapely shape
   - Point-in-polygon check (contains or touches)
   - Returns list of matching boundary dicts
   │
   ▼
7. detect_conflicts(matches):
   - Returns True if rules include both COMPLIANT + VIOLATION types
   - Or if Restricted Zone overlaps anything
   │
   ▼
8a. No conflict → rule_based_status(top_boundary, speed):
    - Permitted Transit / Port Entry Required → Compliant
    - No Anchoring / No Fishing / Restricted Zone → Violation
    - Speed Limit → Violation if speed > 10, else Compliant
    │
    ▼
8b. Conflict detected → ConflictResolver.resolve():
    - Build RAG query from boundary context
    - Retrieve top-K regulatory chunks per jurisdiction
    - Build canonical input (sorted, deterministic)
    - SHA256(canonical_input) → check AI cache
    - Cache hit → reuse cached Gemini response
    - Cache miss → call Gemini (temp=0, JSON output)
    - Validate response schema
    - Normalize to {status, reason, boundary_id, evidence}
    - Cache the response
    - If Gemini fails → deterministic fallback:
        Port Authority > Regional Council > UN Convention
        Conflict if inconclusive
   │
   ▼
9. Compute decision_hash:
   SHA256(event_id + status + reason + boundary_id + evidence)
   │
   ▼
10. Write to database (atomic):
    - Vessel (upsert)
    - TelemetryEvent
    - ComplianceDecision
    - AuditLog (with full AI trace)
    │
    ▼
11. Return 200 with decision + boundary_matches
```

---

## 5. Gemini AI Integration Notes

### SDK Migration

The project uses the **new `google-genai` SDK** (not the deprecated `google-generativeai`).

```python
from google import genai
from google.genai import types as genai_types
from google.genai.types import HttpOptions

client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=HttpOptions(timeout=20000)  # 20s timeout
)

response = client.models.generate_content(
    model="models/gemini-3.6-flash",
    contents=prompt,
    config=genai_types.GenerateContentConfig(
        temperature=0,
        response_mime_type="application/json",
    ),
)
```

### Why temperature=0?

Temperature 0 makes Gemini's output deterministic for the same input. Combined with input caching, this guarantees replay consistency.

### Caching strategy

```
input_hash = SHA256(canonical_json({vessel, boundaries, clauses}))
─► Check ai_decision_cache table
─► Hit:  return cached response (instant, no API call)
─► Miss: call Gemini → store response → return
```

### Fallback chain

```
Gemini call succeeds → use AI decision
        ↓ (failure / timeout / invalid JSON)
Deterministic fallback:
  Port Authority > Regional Council > UN Convention
        ↓ (still ambiguous)
status = "Conflict"
```

### Model name format

The `google-genai` SDK requires the `models/` prefix:
```python
model="models/gemini-3.6-flash"   # correct
model="gemini-3.6-flash"          # also handled by our code
```

### Available models (as of Aug 2026)

Run this to list models available on your API key:
```python
from google import genai
c = genai.Client(api_key="YOUR_KEY")
for m in c.models.list():
    if 'generateContent' in (m.supported_actions or []):
        print(m.name)
```

---

## 6. RAG System Notes

### Pipeline

```
PDF file
  └─► pypdf extracts text page by page
  └─► clean_text() removes extra whitespace
  └─► chunk_text(size=500 words, overlap=80) splits into chunks
  └─► RegulatoryChunk stored in SQL with metadata:
        {document, page, jurisdiction}
  └─► TfidfVectorizer fit on all chunk texts
  └─► Matrix stored in-memory (rebuilt on ingest)
```

### Retrieval

```python
query_vec = vectorizer.transform([query_string])
scores    = cosine_similarity(query_vec, matrix)
# Sorted by score desc, then chunk.id for tie-breaking
# Filtered by jurisdiction if specified
```

### Keyword fallback

If TF-IDF index is empty (no documents ingested), a simple keyword-overlap fallback is used. This ensures the system never crashes, though AI resolution quality degrades.

### Rebuilding the index

The index is rebuilt automatically after every PDF ingest. To force rebuild:
```bash
curl -X POST http://127.0.0.1:5000/api/regulations/reindex
```

---

## 7. Geospatial Engine Notes

### Coordinate convention

GeoJSON uses `[longitude, latitude]` (x, y) order.  
Shapely's `Point` uses `Point(longitude, latitude)`.  
Our code always converts: `Point(lon, lat)` before polygon checks.

### Temporal validity (UTC normalisation)

SQLite stores datetimes as timezone-naive strings. We normalise both sides:
```python
def _ensure_aware(dt):
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt
```

### Jurisdiction priority (for deterministic sort)

```python
JURISDICTION_PRIORITY = {
    "Port Authority":  3,  # highest
    "Regional Council": 2,
    "UN Convention":   1,  # lowest
}
```

### Sort key for precedence

```python
def sort_key(m):
    jur_score   = JURISDICTION_PRIORITY.get(m["jurisdiction"], 0)
    specificity = -m["geometry_area"]   # smaller area = more specific
    return (-jur_score, -m["priority"], specificity, m["boundary_id"])
```

Tie-breaking by `boundary_id` ensures full determinism.

---

## 8. Determinism & Replay Guarantee

### What makes a decision deterministic?

1. **Event ID** = `SHA256(vessel_id + timestamp + source + latitude + longitude)`
   - Same event always has the same ID → deduplication works correctly

2. **Geospatial** = pure Python Shapely (no randomness)

3. **Boundary sort** = stable multi-key sort with `boundary_id` tie-breaker

4. **TF-IDF retrieval** = fixed vocabulary, stable sorting with `chunk.id` tie-breaker

5. **Gemini** = `temperature=0` + response cached by SHA256 input hash

6. **Decision hash** = `SHA256(event_id + status + reason + boundary_id + evidence)`

### Replay guarantee

```
Run 1: same input_hash → same cache hit → same decisions → same output_hash
Run 2: same input_hash → same cache hit → same decisions → same output_hash ✓
```

### What breaks determinism (avoid these)

- ❌ Random UUIDs for event/decision IDs
- ❌ `datetime.now()` in decision logic (use event timestamp)
- ❌ Gemini temperature > 0 without caching
- ❌ Unsorted/unstable data structures in canonical JSON
- ❌ Floating-point precision loss in lat/lon canonicalization

---

## 9. Database Notes

### Tables and purposes

| Table | Notes |
|-------|-------|
| `vessels` | One row per vessel_id; updated on each new event |
| `telemetry_events` | Immutable; `event_id` is SHA256-based PK |
| `boundaries` | `boundary_id` is user-defined (e.g. `PORT_001`) |
| `boundary_rules` | Additional rule metadata per boundary |
| `regulatory_documents` | One row per ingested PDF; `file_hash` prevents re-ingestion |
| `regulatory_chunks` | RAG corpus; unique on `(document_id, chunk_index)` |
| `compliance_decisions` | One per event (unique constraint on `event_id`) |
| `audit_logs` | Full trace including AI reasoning |
| `replay_runs` | Records of each replay execution |
| `ai_decision_cache` | Gemini response cache keyed by input hash |

### Important constraints

- `telemetry_events.event_id` — PRIMARY KEY (SHA256)
- `telemetry_events(vessel_id, timestamp, source)` — UNIQUE (dedup)
- `compliance_decisions.event_id` — UNIQUE (one decision per event)
- `compliance_decisions.decision_hash` — UNIQUE (prevents duplicate decisions)
- `regulatory_documents.file_hash` — UNIQUE (prevents re-ingestion)

### Switching to PostgreSQL

Change `DATABASE_URL` in `.env`:
```env
DATABASE_URL=postgresql://user:password@localhost:5432/maritime_db
```

Install psycopg2:
```bash
pip install psycopg2-binary
```

For production geospatial queries, add PostGIS and use `geoalchemy2`.

---

## 10. Frontend & Google Maps

### Map initialization flow

```
DOMContentLoaded
  └─► initMap() in map.js
      └─► Check window.GOOGLE_MAPS_API_KEY
          ├── Empty → show fallback panel
          └── Set → inject <script> tag with callback=onMapReady
                    └─► onMapReady() called by Google
                        └─► new google.maps.Map(...)
                        └─► flush pending vessels/boundaries
```

### Why the queue pattern?

`loadVessels()` and `loadBoundaries()` run immediately on page load. The Maps script loads asynchronously. The queue holds vessel/boundary data until the map is ready, then renders everything at once.

### Map styles

Custom dark style applied matching the navy/ocean colour scheme. Water is rendered as deep navy (`#0d3b6e`), land as dark blue-grey (`#0d1f35`).

### Boundary polygon colours by rule type

| Rule | Stroke | Use |
|------|--------|-----|
| No Anchoring | `#ff5252` red | Port restrictions |
| Restricted Zone | `#ff1744` bright red | Hard exclusion |
| No Fishing | `#ff9100` orange | Marine reserve |
| Speed Limit | `#ffab00` amber | Channel approach |
| Permitted Transit | `#00c853` green | Safe corridor |
| Port Entry Required | `#00bcd4` cyan | Port zone |

### API key never in frontend source

The key is injected server-side by Jinja2:
```html
<script>
  window.GOOGLE_MAPS_API_KEY = {{ google_maps_api_key|tojson }};
</script>
```

If `GOOGLE_MAPS_API_KEY` is empty string, `tojson` renders `""` and the map shows a fallback panel gracefully.

---

## 11. Testing Guide

### Run all tests

```bash
pytest -v
```

### Run specific test categories

```bash
# Event validation
pytest tests/test_events.py -v

# Duplicate detection
pytest tests/test_duplicates.py -v

# Boundary temporal validity
pytest tests/test_boundaries.py -v

# Conflict resolution + AI fallback
pytest tests/test_conflicts.py -v

# Out-of-order event handling
pytest tests/test_out_of_order.py -v

# Deterministic replay
pytest tests/test_replay.py -v

# Regulation ingestion + audit
pytest tests/test_regulations.py -v
```

### Test configuration

Tests use an **in-memory SQLite database** (isolated per test). The `conftest.py` creates a `TestConfig` class with a temp DB path so tests never touch `maritime.db`.

### Adding a new test

```python
# tests/test_my_feature.py
from tests.helpers import load_boundaries, valid_event

def test_my_case(client):
    load_boundaries(client)  # load sample boundaries
    resp = client.post("/events", json=valid_event(
        latitude=13.0827,
        longitude=80.2707,
        source="AIS"
    ))
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["decision"]["status"] in {"Compliant", "Violation", "Conflict"}
```

---

## 12. Troubleshooting

### "gemini-2.0-flash is no longer available"

The model was deprecated. Solution: ensure `GEMINI_MODEL=gemini-3.6-flash` in `.env`.

### "FutureWarning: All support for google.generativeai has ended"

The project has migrated to `google-genai`. If you see this warning, the old package is still installed but the `AIConflictResolver` now uses `from google import genai` exclusively.

### Gemini calls timing out

Gemini free tier can be slow. The client is configured with a 20s timeout. If it times out:
- The system falls back to deterministic rule-based resolution
- The decision still completes — it just won't have AI evidence
- The audit log records `gemini_used: false`

### "can't compare offset-naive and offset-aware datetimes"

Fixed in the codebase. `_is_temporally_valid()` in `geospatial_engine.py` now normalises all datetimes to UTC before comparison.

### "UNIQUE constraint failed: compliance_decisions.decision_hash"

Fixed. The decision hash now includes `event_id` so two different events at the same location produce different hashes.

### Map shows fallback panel even with API key

1. Check `.env` has `GOOGLE_MAPS_API_KEY=AIzaSy...`
2. Restart Flask (it reads `.env` at startup)
3. Check browser console for "Google Maps failed to load"
4. Verify the key has **Maps JavaScript API** enabled in Google Cloud Console
5. Check for billing/quota restrictions on the key

### Database locked (SQLite)

SQLite allows one writer at a time. If you see `database is locked`:
- Don't run seed script while Flask is running
- Stop Flask, reseed, restart Flask

### Tests hang (Gemini being called in tests)

Tests should never call Gemini — they use `force_ai_fail=True` via `conftest.py`. If you're seeing hangs, check that `Config.GEMINI_API_KEY = ""` is set in `TestConfig`.

---

## 13. Edge Cases Explained

### CASE 1: Duplicate telemetry

Event ID is deterministic: `SHA256(vessel_id + timestamp + source + lat + lon)`. Submitting the same event twice produces the same ID → second attempt finds it in DB → returns 409.

**Test:** `tests/test_duplicates.py::test_duplicate_event`

### CASE 2: Out-of-order events

Events are stored as received but `sort_events()` orders them by `(timestamp, source_priority, event_id)` for replay and batch processing. Individual live events are processed based on their own timestamp, not arrival order.

**Test:** `tests/test_out_of_order.py::test_out_of_order_events`

### CASE 3: Overlapping boundaries

`find_active_boundaries()` iterates all active boundaries and returns **all** matches. The test verifies `PORT_001` and `REGIONAL_001` are both returned for the test coordinates.

**Test:** `tests/test_boundaries.py::test_overlapping_boundaries`

### CASE 4: Conflicting rules

`detect_conflicts()` returns True when matches include both COMPLIANT_RULES (`Permitted Transit`, `Port Entry Required`) and VIOLATION_RULES (`No Anchoring`, etc.). This triggers the RAG → Gemini path.

**Test:** `tests/test_conflicts.py::test_conflicting_rules`

### CASE 5: Missing metadata / malformed input

Pydantic validates all fields before processing. Missing required fields or invalid values return 400 with a structured error.

**Test:** `tests/test_events.py::test_malformed_event`

### CASE 6: Expired boundary

`EXPIRED_001` has `valid_to: 2019-12-31`. The `_is_temporally_valid()` check excludes it for any event with a 2026 timestamp.

**Test:** `tests/test_boundaries.py::test_expired_boundary_ignored`

### CASE 7: Future boundary

`FUTURE_001` has `valid_from: 2030-01-01`. Events before 2030 won't match it.

**Test:** `tests/test_boundaries.py::test_future_boundary_ignored`

### CASE 8: Same coords, different timestamps

Different timestamps produce different event IDs (SHA256 includes timestamp), so they are stored as separate events and receive separate decisions.

**Test:** `tests/test_conflicts.py::test_same_coords_different_timestamps_not_duplicate`

### CASE 9: AI failure fallback

`?force_ai_fail=1` query parameter forces `AIConflictResolver.resolve()` to skip Gemini. The `ConflictResolver._deterministic_fallback()` then applies jurisdiction-based ordering.

**Test:** `tests/test_conflicts.py::test_ai_failure_fallback`

### CASE 10: Deterministic replay

Running the same replay payload twice should produce identical `output_hash` values. The AI cache ensures Gemini is only called once; subsequent replays reuse cached responses.

**Test:** `tests/test_replay.py::test_deterministic_replay`

---

## 14. Configuration Reference

### .env file

```env
# Required for AI conflict resolution
GEMINI_API_KEY=AIzaSy...

# Required for interactive map
GOOGLE_MAPS_API_KEY=AIzaSy...

# Flask security
FLASK_SECRET_KEY=change-me-in-production

# Database (SQLite default, PostgreSQL for production)
DATABASE_URL=sqlite:///maritime.db

# Gemini model (use gemini-3.6-flash for new accounts)
GEMINI_MODEL=gemini-3.6-flash

# Source priority for out-of-order sorting (highest first)
SOURCE_PRIORITY=AIS,satellite,manual

# Max upload size for PDFs and GeoJSON (MB)
MAX_UPLOAD_MB=10

# Flask debug mode
FLASK_DEBUG=1
```

### Source priority explained

`AIS,satellite,manual` means:
- AIS (Automatic Identification System) = most trusted, priority 0
- satellite = priority 1
- manual = least trusted, priority 2

When two events have the same timestamp, lower priority index wins.

### Jurisdiction priority (code-level, not configurable via .env)

In `geospatial_engine.py`:
```python
JURISDICTION_PRIORITY = {
    "Port Authority":  3,
    "Regional Council": 2,
    "UN Convention":   1,
}
```

Port Authority always wins in deterministic fallback within its area.

---

## Notes on Sample Data

### Boundaries

| ID | Name | Jurisdiction | Rule | Validity |
|----|------|-------------|------|---------|
| PORT_001 | Chennai Port Authority Zone | Port Authority | No Anchoring | 2020–2030 ✅ |
| REGIONAL_001 | Regional Transit Corridor | Regional Council | Permitted Transit | 2020–2030 ✅ |
| FISHING_001 | No Fishing Reserve | Regional Council | No Fishing | 2020–2030 ✅ |
| SPEED_001 | Speed Restricted Channel | Port Authority | Speed Limit | 2020–2030 ✅ |
| EXPIRED_001 | Expired Restricted Zone | UN Convention | Restricted Zone | 2018–2019 ❌ |
| FUTURE_001 | Future Environmental Zone | UN Convention | Restricted Zone | 2030–2040 ⏳ |

### Test coordinates

- `lat=13.0827, lon=80.2707` → inside PORT_001 + REGIONAL_001 + SPEED_001 (3 boundaries, conflict)
- `lat=13.0200, lon=80.2200` → inside FISHING_001 only (no conflict)
- `lat=13.0500, lon=80.2000` → no active boundaries (Compliant)

### Sample regulatory PDFs (auto-generated)

Located in `data/regulations/`. These are **DEMO documents** generated by `reportlab`, not real legal documents:

- `port_regulations.pdf` — Port Authority rules (No Anchoring, Speed Limit, precedence)
- `regional_maritime_code.pdf` — Regional Council rules (Permitted Transit, No Fishing)
- `un_maritime_convention.pdf` — UN Convention baseline standards

---

*Last updated: August 2026 — Ascend Hackathon submission*
