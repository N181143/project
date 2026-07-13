"""
Industrial Safety Intelligence — API layer.

Ties together:
  - data_sim: simulated SCADA / gas sensor / PTW / shift feeds
  - risk_engine: Compound Risk Detection Engine + Permit Intelligence Agent
  - incident_rag: Incident Pattern Intelligence (RAG-lite over incident/regulatory corpus)

Run: uvicorn main:app --reload --port 8000
"""
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import data_sim
import risk_engine
import incident_rag

app = FastAPI(title="Industrial Safety Intelligence API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory emergency log (would be a durable store in production)
EMERGENCY_LOG = []


@app.get("/api/zones")
def get_zones():
    return data_sim.zones()


@app.get("/api/snapshot")
def get_snapshot():
    """Single call returning everything the dashboard needs for one refresh cycle:
    sensor readings, active permits, shift log, worker locations, computed risk
    events, permit conflicts, and zone-level heatmap summary."""
    sensor_readings = data_sim.gen_sensor_readings(num_zones_at_risk=2)
    permits = data_sim.gen_permits(active_count=6)
    shift_log = data_sim.gen_shift_log()
    worker_locations = data_sim.gen_worker_locations()

    risk_events = risk_engine.compound_risk_scan(sensor_readings, permits, shift_log)
    conflicts = risk_engine.permit_conflicts(permits)
    heatmap = risk_engine.zone_risk_summary(sensor_readings)

    critical_events = [e for e in risk_events if e["severity"] == "CRITICAL"]
    for e in critical_events:
        EMERGENCY_LOG.append({
            "timestamp": datetime.utcnow().isoformat(),
            "zone_name": e["zone_name"],
            "permit_id": e["permit_id"],
            "score": e["score"],
            "action_taken": e["recommended_action"],
        })

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "zones": data_sim.zones(),
        "sensor_readings": sensor_readings,
        "permits": permits,
        "shift_log": shift_log,
        "worker_locations": worker_locations,
        "risk_events": risk_events,
        "permit_conflicts": conflicts,
        "heatmap": {zid: {"level": v["level"]} for zid, v in heatmap.items()},
        "emergency_log": EMERGENCY_LOG[-10:],
    }


class SearchRequest(BaseModel):
    query: str
    top_k: int = 3


@app.post("/api/incidents/search")
def search_incidents(req: SearchRequest):
    engine = incident_rag.get_engine()
    return {"query": req.query, "results": engine.search(req.query, top_k=req.top_k)}


@app.get("/api/health")
def health():
    return {"status": "ok"}
