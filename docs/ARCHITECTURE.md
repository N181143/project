# Architecture — Zero-Harm Industrial Safety Intelligence

## Problem framing

The Visakhapatnam Steel Plant coke-oven incident (Jan 2025) is the reference case for this
build: the plant had working gas detectors, permit-to-work controls, and SCADA — but no
layer connected those readings to operational decisions in time. This system is that layer.
It doesn't add new sensors; it fuses the outputs of systems that already exist.

## Components

```mermaid
flowchart LR
    subgraph Sources["Plant Data Sources (simulated for demo)"]
        A[Gas / SCADA Sensors]
        B[Permit-to-Work Log]
        C[Shift Changeover Log]
        D[Worker Geolocation]
        E[Historical Incidents +\nOISD / Factory Act / DGMS corpus]
    end

    subgraph Intelligence["Intelligence Layer (backend/)"]
        F[Compound Risk\nDetection Engine\nrisk_engine.py]
        G[Digital Permit\nIntelligence Agent\nrisk_engine.py]
        H[Incident Pattern\nIntelligence — RAG\nincident_rag.py]
    end

    subgraph API["FastAPI Layer (main.py)"]
        I["/api/snapshot"]
        J["/api/incidents/search"]
    end

    subgraph UI["Dashboard (frontend/index.html)"]
        K[Geospatial Safety Heatmap]
        L[Compound Risk Event Feed]
        M[Permit Conflict Panel]
        N[Emergency Response Log]
        O[Incident / Regulatory Search]
    end

    A --> F
    B --> F
    C --> F
    B --> G
    F --> I
    G --> I
    D --> I
    E --> H
    H --> J
    I --> K
    I --> L
    I --> M
    I --> N
    J --> O
    F -. CRITICAL trigger .-> N
```

## Why this maps to the problem statement's "what you may build" list

| Problem statement building block            | Implementation |
|-----------------------------------------------|-----------------|
| Compound Risk Detection Engine                | `risk_engine.compound_risk_scan` — correlates gas trend, permit type, and shift-changeover timing into a single 0–100 severity score with a fully auditable signal list |
| Geospatial Safety Heatmap                     | `frontend/index.html` SVG plant layout, colored per-zone from `risk_engine.zone_risk_summary`, overlaid with live worker positions |
| Incident Pattern Intelligence (RAG)           | `incident_rag.py` — TF-IDF retrieval over near-miss reports and OISD/Factory Act/DGMS extracts, returns cited, scored passages |
| Digital Permit Intelligence Agent             | `risk_engine.permit_conflicts` — flags dangerous concurrent permit combinations (e.g. Hot Work + Confined Space Entry in the same zone) |
| Emergency Response Orchestrator               | `main.py` snapshot handler appends CRITICAL-severity events to an emergency log the moment they're detected — the seed of an auto-evacuation/alerting workflow |
| Quality & Compliance Audit Agent              | Regulatory corpus (OISD/Factory Act/DGMS extracts) is already wired into the same RAG index, ready to be queried against current procedures in a fuller build |

## Design choices & what's simulated vs. production-ready

- **Simulated:** SCADA/gas sensor feed, PTW system, shift log, worker geolocation
  (`backend/data_sim.py`). In production these become connectors into the plant's
  actual SCADA historian, PTW software (e.g. e-Permit systems), and an RTLS/UWB worker
  tracking feed. The rest of the pipeline is agnostic to where the data comes from —
  swapping `data_sim.py` for real connectors requires no changes downstream.
- **Rule-based compound risk scoring:** chosen over a black-box model for a first
  version because safety officers and regulators need to see *why* an alert fired
  (see `signals` field on every event). The scoring weights are tunable and are a
  natural target for supervised learning once labeled incident/near-miss outcomes
  are available — the incident corpus already used for RAG doubles as training data
  for that step.
- **RAG retrieval:** TF-IDF + cosine similarity, intentionally dependency-light so it
  runs fully offline (relevant for plant networks that are often air-gapped or have
  restricted internet access). A production version would swap in an embeddings
  model and optionally add an LLM generation step (e.g. via the Anthropic API) on
  top of the same retrieved, cited passages to produce natural-language answers.
- **Emergency Response Orchestrator:** the demo shows detection → logged action
  recommendation. A production version would extend this to actually call
  evacuation/PA systems, SMS/email alerting APIs, and auto-generate the preliminary
  regulatory incident report, gated by a human-in-the-loop confirmation step for
  actions above a defined blast radius — the same pattern used in the Cyber
  Resilience problem statement's SOAR orchestrator.

## Running it

See `README.md`.
