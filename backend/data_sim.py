"""
Synthetic data generator for the Industrial Safety Intelligence demo.

Simulates the kind of feeds a real plant would expose:
 - Gas / SCADA sensor readings across plant zones
 - Permit-to-work (PTW) log entries
 - Shift changeover records
 - Worker geolocation (for the geospatial heatmap)

This is illustrative synthetic data standing in for real IoT/SCADA/PTW
system integrations, which would be wired in via the connectors listed
in ARCHITECTURE.md for a production deployment.
"""
import random
import time
from datetime import datetime, timedelta

random.seed(42)

ZONES = [
    {"id": "Z1", "name": "Coke Oven Battery",     "x": 120, "y": 90,  "hazard_class": "high"},
    {"id": "Z2", "name": "Gas Cleaning Plant",     "x": 260, "y": 90,  "hazard_class": "high"},
    {"id": "Z3", "name": "Blast Furnace Yard",     "x": 400, "y": 90,  "hazard_class": "high"},
    {"id": "Z4", "name": "Sinter Plant",           "x": 120, "y": 230, "hazard_class": "medium"},
    {"id": "Z5", "name": "Rolling Mill",           "x": 260, "y": 230, "hazard_class": "medium"},
    {"id": "Z6", "name": "Raw Material Yard",      "x": 400, "y": 230, "hazard_class": "low"},
    {"id": "Z7", "name": "Effluent Treatment",     "x": 120, "y": 370, "hazard_class": "medium"},
    {"id": "Z8", "name": "Admin / Control Room",   "x": 260, "y": 370, "hazard_class": "low"},
    {"id": "Z9", "name": "Confined Space - Duct 4","x": 400, "y": 370, "hazard_class": "high"},
]

GASES = ["CO", "H2S", "CH4", "O2_deficiency"]

# Thresholds beyond which a single-sensor reading itself is already dangerous
GAS_THRESHOLDS = {"CO": 50, "H2S": 10, "CH4": 25, "O2_deficiency": 19.5}

PERMIT_TYPES = ["Hot Work", "Confined Space Entry", "Excavation", "Electrical Isolation", "Working at Height"]

WORKERS = [f"W-{i:03d}" for i in range(1, 41)]


def _now():
    return datetime.utcnow()


def gen_sensor_readings(num_zones_at_risk=2):
    """Generate one snapshot of gas sensor readings per zone.
    A small number of zones are deliberately pushed toward elevated
    (but not always individually alarming) readings, to demonstrate
    the compound-risk case."""
    at_risk_zones = random.sample([z["id"] for z in ZONES if z["hazard_class"] != "low"], num_zones_at_risk)
    readings = []
    for z in ZONES:
        elevated = z["id"] in at_risk_zones
        for gas in GASES:
            base = {
                "CO": random.uniform(5, 20),
                "H2S": random.uniform(0.5, 3),
                "CH4": random.uniform(1, 8),
                "O2_deficiency": random.uniform(20.5, 21),
            }[gas]
            if elevated:
                bump = {
                    "CO": random.uniform(20, 45),
                    "H2S": random.uniform(4, 9),
                    "CH4": random.uniform(10, 22),
                    "O2_deficiency": -random.uniform(0.8, 2.0),
                }[gas]
                value = base + bump
            else:
                value = base
            readings.append({
                "zone_id": z["id"],
                "zone_name": z["name"],
                "gas": gas,
                "value": round(value, 2),
                "threshold": GAS_THRESHOLDS[gas],
                "over_threshold": value >= GAS_THRESHOLDS[gas] if gas != "O2_deficiency" else value <= GAS_THRESHOLDS[gas],
                "timestamp": _now().isoformat(),
            })
    return readings


def gen_permits(active_count=6):
    permits = []
    zone_ids = [z["id"] for z in ZONES]
    for i in range(active_count):
        zone = random.choice(zone_ids)
        ptype = random.choice(PERMIT_TYPES)
        start = _now() - timedelta(minutes=random.randint(5, 180))
        permits.append({
            "permit_id": f"PTW-{1000+i}",
            "type": ptype,
            "zone_id": zone,
            "zone_name": next(z["name"] for z in ZONES if z["id"] == zone),
            "issued_to": random.choice(WORKERS),
            "start_time": start.isoformat(),
            "duration_min": random.choice([60, 90, 120, 180]),
            "status": "active",
        })
    return permits


def gen_shift_log():
    return {
        "current_shift": random.choice(["A", "B", "C"]),
        "changeover_in_min": random.randint(5, 240),
        "workers_on_site": random.sample(WORKERS, random.randint(15, 30)),
    }


def gen_worker_locations():
    locs = []
    for w in random.sample(WORKERS, random.randint(15, 30)):
        z = random.choice(ZONES)
        locs.append({
            "worker_id": w,
            "zone_id": z["id"],
            "x": z["x"] + random.randint(-30, 30),
            "y": z["y"] + random.randint(-30, 30),
        })
    return locs


def zones():
    return ZONES
