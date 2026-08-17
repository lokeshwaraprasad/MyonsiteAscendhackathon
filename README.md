# 🚢 Real-Time Maritime Compliance Monitoring System
### AI-Driven Conflict Resolution · Deterministic Replay · Full Audit Trail

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=flat-square&logo=sqlite)
![Gemini](https://img.shields.io/badge/Gemini_AI-3.6_Flash-4285F4?style=flat-square&logo=google)
![Tests](https://img.shields.io/badge/Tests-19_Passing-00C853?style=flat-square&logo=pytest)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)

---

## 📋 Overview

A **production-style MVP** for real-time maritime compliance monitoring that:

- Ingests vessel telemetry via HTTP POST with deduplication and idempotency
- Performs deterministic **geospatial point-in-polygon** checks against maritime boundaries
- Detects **overlapping and conflicting** regulations between jurisdictions
- Resolves conflicts using **RAG + Gemini AI** with regulatory PDF evidence
- Produces **deterministic, auditable, replayable** compliance decisions
- Serves a **dark maritime dashboard** with Google Maps, vessel tracking, and audit trail

---

## 🎯 Problem Statement

Maritime vessels operate across overlapping jurisdictions — Port Authorities, Regional Councils, and UN Conventions may impose contradictory rules in the same geographic area. Operators need a system that:

1. Reliably ingests telemetry (handling duplicates, delays, out-of-order events)
2. Determines which regulations apply at a given position and timestamp
3. Resolves conflicts using actual regulatory documents
4. Produces explainable, deterministic decisions with full audit trails

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Ingestion
        A[POST /events] --> B[Pydantic Validation]
        B --> C[SHA256 Deduplication]
    end

    subgraph GeospatialEngine
        C --> D[Shapely Point-in-Polygon]
        D --> E[Temporal Validity Filter]
        E --> F{Conflict Detected?}
    end

    subgraph AI_Resolution
        F -->|Yes| G[TF-IDF RAG Retrieval]
        G --> H[Gemini 3.6 Flash temp=0]
        H --> I{Valid JSON Response?}
        I -->|No| J[Deterministic Fallback]
        I -->|Yes| K[Cache by input_hash]
    end

    subgraph Storage
        F -->|No| L[Rule-Based Decision]
        K --> M[Compliance Decision]
        J --> M
        L --> M
        M --> N[(SQLite)]
        M --> O[Audit Log]
        K --> P[AI Cache]
    end

    subgraph Frontend
        N --> Q[Flask APIs]
        Q --> R[Dashboard]
        R --> S[Google Maps]
    end
```

---

## ✨ Key Features

| Feature | Details |
|---------|---------|
| 🛰️ **Telemetry Ingestion** | POST `/events` with Pydantic validation, SHA256 dedup, 409 on duplicate |
| 🗺️ **Geospatial Engine** | Shapely point-in-polygon, temporal validity, conflict detection |
| 📚 **RAG Pipeline** | TF-IDF over SQL-stored chunks from regulatory PDFs |
| 🤖 **Gemini AI Resolver** | temperature=0, structured JSON output, cached by input hash |
| 🔁 **Deterministic Replay** | Same input → same output hash, side-effect free |
| 🔒 **Audit Trail** | Every decision logged with AI trace, hashes, retrieved clauses |
| 🗺️ **Interactive Map** | Google Maps with vessel markers, boundary polygons, info windows |
| 🧪 **Test Suite** | 19 pytest tests covering all edge cases |

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, Flask 3.0, SQLAlchemy 2.0 |
| Database | SQLite (default), easily swappable to PostgreSQL |
| Geospatial | Shapely 2.0, GeoPandas |
| AI | Google Gemini 3.6 Flash (inference only, temperature=0) |
| RAG | TF-IDF + cosine similarity (scikit-learn, no external vector DB) |
| PDF | pypdf (extraction), reportlab (sample doc generation) |
| Validation | Pydantic v2 |
| Frontend | HTML5, Bootstrap 5.3, JavaScript ES6+, Google Maps JS API |
| Testing | pytest 8+, pytest-flask |

---

## 🗄️ Database Schema

```
vessels               telemetry_events       compliance_decisions
─────────────         ────────────────       ────────────────────
vessel_id (PK)        event_id (PK/SHA256)   id (PK)
name                  vessel_id (FK)         event_id (FK, unique)
vessel_type           latitude               vessel_id (FK)
flag                  longitude              status
last_latitude         timestamp              reason
last_longitude        source                 boundary_id
last_status           speed_knots            evidence (JSON)
                      received_at            decision_hash (unique)

boundaries            regulatory_documents   audit_logs
──────────            ────────────────────   ──────────
boundary_id (PK)      id (PK)                id (PK)
name                  filename (unique)      event_id
jurisdiction          title                  decision_time
geometry (GeoJSON)    jurisdiction           input_events (JSON)
priority              file_hash (unique)     resolved_status
rule_type             uploaded_at            ai_decision_trace (JSON)
valid_from/valid_to                          decision_hash

ai_decision_cache     replay_runs            boundary_rules
─────────────────     ───────────            ──────────────
input_hash (PK)       replay_id (PK)         id (PK)
response_json         input_hash             boundary_id (FK)
model                 output_hash            rule_type
created_at            result_payload         precedence_weight
```

---

## 🚀 Quick Start

### 1 — Clone & install

```bash
git clone <repo-url>
cd MyonsiteAscendhackathon

python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2 — Configure environment

```bash
# Windows
copy .env.example .env
# macOS/Linux
cp .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GOOGLE_MAPS_API_KEY=your_google_maps_key_here
FLASK_SECRET_KEY=change-me-in-production
DATABASE_URL=sqlite:///maritime.db
GEMINI_MODEL=gemini-3.6-flash
SOURCE_PRIORITY=AIS,satellite,manual
```

> **Note:** Both API keys are optional — the app runs without them using deterministic fallback (no AI) and a fallback map panel.

### 3 — Seed database

```bash
python scripts/seed_database.py
```

This creates:
- 10 sample vessels
- 6 maritime boundaries (including overlapping, expired, future)
- 3 regulatory PDFs (auto-generated demo documents)
- 10 telemetry events with compliance decisions

### 4 — Start the server

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

---

## 📡 API Reference

### Health & Stats

```bash
# System health
curl http://127.0.0.1:5000/api/health

# Summary statistics
curl http://127.0.0.1:5000/api/stats
```

### Telemetry Events

```bash
# Submit a vessel event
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

# Submit a DUPLICATE (returns 409)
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

# Trigger AI failure fallback (for testing)
curl -X POST "http://127.0.0.1:5000/events?force_ai_fail=1" \
  -H "Content-Type: application/json" \
  -d '{
    "vessel_id": "VESSEL_TEST",
    "latitude": 13.0827,
    "longitude": 80.2707,
    "timestamp": "2026-08-17T16:00:00Z",
    "source": "AIS",
    "speed_knots": 5.0
  }'

# Malformed event (returns 400)
curl -X POST http://127.0.0.1:5000/events \
  -H "Content-Type: application/json" \
  -d '{"vessel_id": "X", "latitude": 999}'
```

### Vessels

```bash
# List all vessels
curl http://127.0.0.1:5000/api/vessels

# Get single vessel
curl http://127.0.0.1:5000/api/vessels/VESSEL001

# Get vessel history (events + decisions)
curl http://127.0.0.1:5000/api/vessels/VESSEL001/history
```

### Boundaries

```bash
# List all boundaries
curl http://127.0.0.1:5000/api/boundaries

# Get single boundary
curl http://127.0.0.1:5000/api/boundaries/PORT_001

# Import GeoJSON boundaries
curl -X POST http://127.0.0.1:5000/api/boundaries/import \
  -H "Content-Type: application/json" \
  -d @data/boundaries/sample_boundaries.geojson
```

### Decisions & Audit

```bash
# List all decisions
curl http://127.0.0.1:5000/api/decisions

# Get single decision
curl http://127.0.0.1:5000/api/decisions/1

# Get audit trail for an event
curl http://127.0.0.1:5000/api/audit/<event_id>
```

### Regulations

```bash
# List ingested documents
curl http://127.0.0.1:5000/api/regulations

# Ingest all PDFs from data/regulations/
curl -X POST http://127.0.0.1:5000/api/regulations/ingest

# Upload a specific PDF
curl -X POST http://127.0.0.1:5000/api/regulations/ingest \
  -F "file=@/path/to/regulation.pdf" \
  -F "jurisdiction=Port Authority"

# Rebuild RAG index
curl -X POST http://127.0.0.1:5000/api/regulations/reindex
```

### Replay

```bash
# Run deterministic replay
curl -X POST http://127.0.0.1:5000/events/replay \
  -H "Content-Type: application/json" \
  -d @data/telemetry/replay_case.json

# Run replay from CLI
python scripts/replay_events.py --file data/telemetry/replay_case.json

# Run replay TWICE — output_hash must be identical
python scripts/replay_events.py --file data/telemetry/replay_case.json
python scripts/replay_events.py --file data/telemetry/replay_case.json
```

---

## 🧪 Running Tests

```bash
# Run all tests
pytest -v

# Run a specific test file
pytest tests/test_events.py -v
pytest tests/test_duplicates.py -v
pytest tests/test_boundaries.py -v
pytest tests/test_conflicts.py -v
pytest tests/test_replay.py -v
pytest tests/test_regulations.py -v
pytest tests/test_out_of_order.py -v
```

Expected output: **19 passed**

---

## 🔁 Deterministic Replay Architecture

```
Input Events
    │
    ▼
Sort by (timestamp, source_priority, event_id)
    │
    ▼
Canonical JSON  ──► SHA256 ──► input_hash
    │
    ▼
For each event:
  Point-in-Polygon (deterministic Shapely)
    │
    ▼
  Conflict? ──No──► Rule-Based Decision
    │ Yes
    ▼
  TF-IDF Retrieval (ranked deterministically)
    │
    ▼
  AI Cache lookup by input_hash
    │ Miss               │ Hit
    ▼                    ▼
  Gemini (temp=0)    Reuse cached response
    │
    ▼
  Normalize + Validate
    │
    ▼
SHA256(status + reason + boundary_id + evidence + event_id)
    ──► decision_hash
    │
    ▼
SHA256(all decisions) ──► output_hash

✅ Same input → same output_hash every time
```

## 🔐 Deterministic Decision Guarantee

| Step | Mechanism |
|------|-----------|
| Input canonicalization | `json.dumps(sort_keys=True)` |
| Event identity | `SHA256(vessel_id + timestamp + source + lat + lon)` |
| AI result caching | Keyed by SHA256 of canonical input |
| Gemini temperature | Always `0` (deterministic sampling) |
| Decision hash | `SHA256(event_id + status + reason + boundary_id + evidence)` |
| Replay | Identical input → cache hit → identical output |

---

## 📋 Edge Case Coverage

| Edge Case | Input | Expected | Test |
|-----------|-------|----------|------|
| Duplicate event | Same event twice | 409 Conflict | `test_duplicate_event` |
| Out-of-order | 10:00, 10:05, 10:02 | Sorted by timestamp | `test_out_of_order_events` |
| Overlapping boundaries | lat=13.0827, lon=80.2707 | PORT_001 + REGIONAL_001 detected | `test_overlapping_boundaries` |
| Conflicting rules | No Anchoring + Permitted Transit | AI/RAG resolves | `test_conflicting_rules` |
| Missing metadata | `{"vessel_id":"X"}` | 400 Bad Request | `test_malformed_event` |
| Expired boundary | EXPIRED_001 (valid_to=2019) | Ignored | `test_expired_boundary_ignored` |
| Future boundary | FUTURE_001 (valid_from=2030) | Ignored | `test_future_boundary_ignored` |
| Same coords, diff timestamps | Same lat/lon, different timestamps | NOT duplicate | `test_same_coords_different_timestamps_not_duplicate` |
| AI failure | `?force_ai_fail=1` | Deterministic fallback | `test_ai_failure_fallback` |
| Deterministic replay | Same payload twice | Identical output_hash | `test_deterministic_replay` |
| Replay isolation | Replay a new vessel | Production DB unchanged | `test_replay_does_not_modify_production` |

---

## ⚙️ Environment Variables

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `GEMINI_API_KEY` | No | Google Gemini API key (get from AI Studio) | — |
| `GOOGLE_MAPS_API_KEY` | No | Google Maps JS API key | — |
| `FLASK_SECRET_KEY` | Yes | Flask session secret | `dev-secret-key` |
| `DATABASE_URL` | No | SQLAlchemy DB URI | `sqlite:///maritime.db` |
| `GEMINI_MODEL` | No | Gemini model name | `gemini-3.6-flash` |
| `SOURCE_PRIORITY` | No | Event source ordering | `AIS,satellite,manual` |
| `MAX_UPLOAD_MB` | No | Max file upload size | `10` |
| `FLASK_DEBUG` | No | Enable debug mode | `1` |

---

## 📁 Project Structure

```
MyonsiteAscendhackathon/
│
├── app.py                      # Flask app factory + entry point
├── config.py                   # Config from .env
├── requirements.txt
├── .env                        # Your secrets (gitignored)
├── .env.example                # Template
├── .gitignore
├── README.md                   # This file
├── NOTES.md                    # Detailed developer notes
├── pytest.ini
│
├── api/                        # Flask blueprints
│   ├── events.py               # POST /events
│   ├── vessels.py              # GET /api/vessels
│   ├── boundaries.py           # GET /api/boundaries, POST import
│   ├── decisions.py            # GET /api/decisions, /api/audit
│   ├── replay.py               # POST /events/replay
│   ├── regulations.py          # POST /api/regulations/ingest
│   └── health.py               # GET /api/health, /api/stats
│
├── models/                     # SQLAlchemy models
│   ├── database.py             # db = SQLAlchemy()
│   ├── vessel.py
│   ├── telemetry.py
│   ├── boundary.py
│   ├── boundary_rule.py
│   ├── decision.py
│   ├── audit.py
│   ├── regulation.py
│   ├── regulatory_chunk.py
│   ├── replay.py
│   └── ai_cache.py
│
├── services/                   # Business logic
│   ├── event_processor.py      # Main pipeline orchestrator
│   ├── geospatial_engine.py    # Point-in-polygon, conflict detection
│   ├── boundary_resolver.py    # Wraps geospatial engine
│   ├── conflict_resolver.py    # Orchestrates RAG + AI
│   ├── gemini_service.py       # Gemini AI client (google-genai SDK)
│   ├── rag_service.py          # TF-IDF retrieval
│   ├── pdf_service.py          # PDF extraction + chunking
│   ├── regulation_ingestion.py # PDF → DB → RAG index
│   ├── replay_service.py       # Side-effect-free replay
│   ├── audit_service.py        # Audit log creation
│   └── hashing_service.py      # SHA256 helpers
│
├── utils/
│   ├── validators.py           # Pydantic EventPayload
│   ├── geojson_utils.py        # Shapely helpers
│   └── canonical_json.py       # Deterministic JSON serialisation
│
├── templates/
│   └── dashboard.html          # Jinja2 dashboard
│
├── static/
│   ├── css/style.css           # Dark maritime theme
│   └── js/
│       ├── dashboard.js        # Data loading + UI logic
│       ├── map.js              # Google Maps integration
│       └── replay.js           # Replay panel
│
├── data/
│   ├── boundaries/
│   │   └── sample_boundaries.geojson
│   ├── regulations/            # PDF documents (auto-generated)
│   └── telemetry/
│       └── replay_case.json
│
├── scripts/
│   ├── seed_database.py        # Full DB seed
│   ├── ingest_regulations.py   # Ingest PDFs only
│   ├── replay_events.py        # CLI replay runner
│   └── generate_fixtures.py    # Generate sample PDFs
│
├── tests/
│   ├── conftest.py
│   ├── helpers.py
│   ├── test_events.py
│   ├── test_duplicates.py
│   ├── test_out_of_order.py
│   ├── test_boundaries.py
│   ├── test_conflicts.py
│   ├── test_replay.py
│   └── test_regulations.py
│
└── outputs/
    ├── audit/
    └── decisions/
```

---

## 🔒 Security

- API keys loaded from `.env` only — never hardcoded
- `.env` is gitignored
- SQL injection prevented via SQLAlchemy ORM
- File uploads: type validation, secure filenames, size limit
- Stack traces never exposed to API clients
- Gemini API key never sent to frontend

## ⚡ Performance Notes

- Gemini called **only** when regulatory conflicts are detected
- AI responses cached by SHA256 input hash (no repeat calls for same scenario)
- TF-IDF index rebuilt on ingest, not per-request
- Target: <500ms for non-Gemini event processing

## ⚠️ Limitations

- SQLite is suitable for demo; production should use PostgreSQL + PostGIS
- TF-IDF RAG is lightweight — semantic embeddings would improve clause retrieval
- Sample regulatory PDFs are **demo documents** — not official legal advice
- Gemini free tier may be slow; 20s timeout with deterministic fallback

## 🔮 Future Enhancements

- PostGIS for spatial indexing on large boundary sets
- Sentence-transformer embeddings for semantic RAG
- Firebase authentication for multi-user access
- Event streaming via Server-Sent Events
- AIS feed integration (live vessel data)

---

## 👥 Team

Built for the **Ascend Hackathon** — Real-Time Maritime Compliance Monitoring with AI-Driven Conflict Resolution.

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

> ⚠️ Sample regulatory documents are marked **DEMO / SAMPLE REGULATION** and are not official legal advice.
