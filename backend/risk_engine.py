"""
Compound Risk Detection Engine + Digital Permit Intelligence Agent.

The core thesis of this hackathon problem statement is: individual sensors
already fire correctly, but nobody fuses them. This module is the fusion
layer. It looks for co-occurring conditions across gas readings, active
permits, and shift changeover timing that, together, indicate a
materially higher risk than any single signal would suggest.
"""
from collections import defaultdict


# Rules encode known dangerous *combinations*, each with a base severity
# weight and a human-readable rationale. In production these would be
# learned/tuned against historical incident data (see incident_rag.py),
# and/or replaced by a trained classifier; the rule layer keeps the
# demo's reasoning fully auditable, which matters a lot for a safety
# system a regulator or plant manager has to trust.
HAZARDOUS_PERMIT_TYPES = {"Hot Work", "Confined Space Entry", "Electrical Isolation"}


def _gas_risk_for_zone(readings_by_zone, zone_id):
    zone_readings = readings_by_zone.get(zone_id, [])
    over = [r for r in zone_readings if r["over_threshold"]]
    near = [r for r in zone_readings
            if not r["over_threshold"] and
            (r["value"] >= 0.7 * r["threshold"] if r["gas"] != "O2_deficiency"
             else r["value"] <= r["threshold"] + 0.5)]
    return over, near


def compound_risk_scan(sensor_readings, permits, shift_log):
    """Returns a list of risk events, each with a severity score (0-100),
    the contributing signals, and a recommended action."""
    readings_by_zone = defaultdict(list)
    for r in sensor_readings:
        readings_by_zone[r["zone_id"]].append(r)

    permits_by_zone = defaultdict(list)
    for p in permits:
        permits_by_zone[p["zone_id"]].append(p)

    events = []

    for zone_id, zone_permits in permits_by_zone.items():
        over, near = _gas_risk_for_zone(readings_by_zone, zone_id)
        zone_name = zone_permits[0]["zone_name"]

        for p in zone_permits:
            score = 0
            signals = []

            if p["type"] in HAZARDOUS_PERMIT_TYPES:
                score += 20
                signals.append(f"Active {p['type']} permit ({p['permit_id']})")

            if over:
                gases = ", ".join(f"{r['gas']}={r['value']}" for r in over)
                score += 45
                signals.append(f"Gas reading(s) over threshold in {zone_name}: {gases}")
            elif near:
                gases = ", ".join(f"{r['gas']}={r['value']}" for r in near)
                score += 25
                signals.append(f"Gas reading(s) approaching threshold in {zone_name}: {gases}")

            if shift_log["changeover_in_min"] <= 20:
                score += 15
                signals.append(
                    f"Shift changeover in {shift_log['changeover_in_min']} min "
                    f"(handoff window — historically correlated with missed conditions)"
                )

            if p["type"] == "Confined Space Entry" and (over or near):
                score += 15
                signals.append("Confined space entry compounding gas accumulation risk")

            if score == 0:
                continue

            score = min(score, 100)
            severity = "CRITICAL" if score >= 70 else "ELEVATED" if score >= 40 else "WATCH"

            if severity == "CRITICAL":
                action = ("Suspend permit, evacuate non-essential personnel from zone, "
                          "dispatch gas testing team, notify shift supervisor immediately.")
            elif severity == "ELEVATED":
                action = ("Increase gas monitoring frequency, brief incoming shift on active permit "
                          "and current readings, hold secondary work in zone pending gas re-check.")
            else:
                action = "Log and monitor; no immediate action required."

            events.append({
                "zone_id": zone_id,
                "zone_name": zone_name,
                "permit_id": p["permit_id"],
                "permit_type": p["type"],
                "worker": p["issued_to"],
                "severity": severity,
                "score": score,
                "signals": signals,
                "recommended_action": action,
            })

    events.sort(key=lambda e: -e["score"])
    return events


def permit_conflicts(permits):
    """Digital Permit Intelligence Agent: flags simultaneous permits in the
    same zone whose combination is itself dangerous (e.g. Hot Work +
    Confined Space Entry issued for the same area at overlapping times)."""
    by_zone = defaultdict(list)
    for p in permits:
        by_zone[p["zone_id"]].append(p)

    conflicts = []
    for zone_id, zone_permits in by_zone.items():
        if len(zone_permits) < 2:
            continue
        types = {p["type"] for p in zone_permits}
        if "Hot Work" in types and ("Confined Space Entry" in types or "Electrical Isolation" in types):
            conflicts.append({
                "zone_id": zone_id,
                "zone_name": zone_permits[0]["zone_name"],
                "permits": [p["permit_id"] for p in zone_permits],
                "reason": (
                    "Hot Work permit issued concurrently with Confined Space Entry / "
                    "Electrical Isolation in the same zone — this exact combination has "
                    "preceded fatal incidents in industry incident records."
                ),
            })
    return conflicts


def zone_risk_summary(sensor_readings):
    """Aggregate risk level per zone for the geospatial heatmap."""
    readings_by_zone = defaultdict(list)
    for r in sensor_readings:
        readings_by_zone[r["zone_id"]].append(r)

    summary = {}
    for zone_id, readings in readings_by_zone.items():
        over = [r for r in readings if r["over_threshold"]]
        near_count = sum(
            1 for r in readings
            if not r["over_threshold"] and
            (r["value"] >= 0.7 * r["threshold"] if r["gas"] != "O2_deficiency" else r["value"] <= r["threshold"] + 0.5)
        )
        if over:
            level = "high"
        elif near_count > 0:
            level = "medium"
        else:
            level = "low"
        summary[zone_id] = {"level": level, "readings": readings}
    return summary
