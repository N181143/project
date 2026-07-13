# Zero-Harm — AI-Powered Industrial Safety Intelligence

**ET AI Hackathon 2026 — Problem Statement 1: AI-Powered Industrial Safety Intelligence for Zero-Harm Operations**

A working prototype of the "intelligence layer" India's heavy industrial sector is missing:
a system that fuses gas/SCADA sensor data, permit-to-work logs, shift changeover records,
and historical incident/regulatory knowledge into one real-time compound-risk picture —
and flags dangerous combinations *before* they escalate, not after.

> Built in response to the finding that in incidents like the Jan 2025 Visakhapatnam Steel
> Plant coke-oven explosion, the sensors and controls existed and worked — but nothing
> connected their readings to a decision in time.

## What's in this prototype

| Module | What it does |
|---|---|
| **Compound Risk Detection Engine** | Correlates gas sensor trends, active permit type, and shift-changeover timing to score risk 0–100, with every contributing signal shown (not a black box) |
| **Geospatial Safety Heatmap** | Live SVG plant layout, zones colored by risk level, worker positions overlaid |
| **Digital Permit Intelligence Agent** | Flags dangerous concurrent permit combinations (e.g. Hot Work + Confined Space Entry in the same zone) |
| **Incident Pattern Intelligence (RAG)** | Search historical near-misses and OISD / Factory Act / DGMS regulatory extracts, with cited, scored results |
| **Emergency Response Log** | Every CRITICAL-severity detection is auto-logged with a recommended immediate action — the seed of an automated evacuation/alert orchestrator |

Full architecture, and how each piece maps to the hackathon's suggested building blocks,
is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Quick start

Requires Python 3.10+.

```bash
# 1. Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 2. Frontend — in a second terminal, from the project root
cd frontend
python3 -m http.server 5500
```

Open `http://localhost:5500` in a browser. The dashboard polls `http://localhost:8000`
every 8 seconds for a fresh snapshot (new simulated sensor/permit conditions each cycle),
so risk levels and events will visibly change as you watch it.

Try the search box with queries like:
- `confined space entry gas trend before authorization`
- `hot work permit near electrical isolation`
- `shift handover gas reading not logged`

## Project structure

```
industrial-safety-intelligence/
├── backend/
│   ├── main.py            # FastAPI app: /api/snapshot, /api/incidents/search, /api/zones
│   ├── data_sim.py         # Simulated SCADA/gas/permit/shift/worker feeds
│   ├── risk_engine.py      # Compound Risk Detection Engine + Permit Intelligence Agent
│   ├── incident_rag.py     # TF-IDF retrieval over incident + regulatory corpus
│   └── requirements.txt
├── frontend/
│   └── index.html          # Single-page command-center dashboard (vanilla JS + SVG)
├── data/
│   └── incident_corpus.txt # Sample near-miss reports + OISD/Factory Act/DGMS extracts
└── docs/
    └── ARCHITECTURE.md
```

## Judging-criteria notes

- **Innovation** — fuses signals no single sensor/system would flag alone, and treats
  regulatory text and near-miss history as a live, queryable intelligence source rather
  than static documents.
- **Business impact** — targets the exact failure mode named in the problem statement:
  "data present, but unacted upon." Every recommended action is concrete and immediate.
- **Technical excellence** — clean separation between data sources, scoring logic, and
  presentation; scoring is auditable (every event lists its contributing signals) rather
  than opaque, which matters for a system that has to be trusted in a safety-critical
  environment.
- **Scalability** — `data_sim.py` is a drop-in replacement point for real SCADA/PTW/RTLS
  connectors; the rest of the pipeline doesn't change. See `ARCHITECTURE.md`.
- **UX** — a single-screen command-center view: heatmap, live risk feed, conflicts, and
  emergency log all visible at once, plus a natural-language search over incident history.

## Roadmap beyond this prototype

- Swap simulated feeds for real SCADA historian / e-Permit / RTLS integrations.
- Replace rule-based scoring with a model trained on labeled incident outcomes once
  available, keeping the current signal list as the explainability layer on top.
- Add an LLM generation step over the RAG retrieval (e.g. Anthropic API) for natural-
  language answers with citations, and extend the Emergency Response Log into an actual
  orchestrator (PA system, SMS/email alerts, auto-drafted regulatory incident report),
  gated by human confirmation above a defined blast-radius threshold.
