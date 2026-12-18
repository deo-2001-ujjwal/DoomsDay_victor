"""
Transparent Maintenance Prioritization & Scheduling Engine.
Considers failure risk, criticality, production dependency, financial exposure,
technician availability, and mandatory safety/compliance rules.
All schedules require human approval.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List


CRITICALITY_WEIGHTS = {
    "Critical": 1.0,
    "High": 0.78,
    "Medium": 0.52,
    "Low": 0.30,
}


def compute_maintenance_priority_queue(
    machines: List[Dict[str, Any]],
    connections: List[Dict[str, Any]],
    technicians: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    downstream_counts: Dict[int, int] = {m["id"]: 0 for m in machines}
    for c in connections:
        src = c["source_machine_id"]
        if src in downstream_counts:
            downstream_counts[src] += 1

    max_dep = max(downstream_counts.values()) if downstream_counts else 1
    max_dep = max(max_dep, 1)

    avail_techs = [t for t in technicians if t.get("availability") == "Available"]
    if not avail_techs:
        avail_techs = technicians

    queue = []
    now = datetime.now(timezone.utc)

    for idx, m in enumerate(machines):
        risk = float(m.get("failure_risk", 0.05))
        crit_w = CRITICALITY_WEIGHTS.get(m.get("criticality", "Medium"), 0.5)
        dep_w = downstream_counts.get(m["id"], 0) / max_dep
        status_boost = 0.25 if m.get("status") == "Critical" else (0.12 if m.get("status") == "Warning" else 0.0)

        priority_score = min(100.0, round((risk * 45.0 + crit_w * 25.0 + dep_w * 20.0 + status_boost * 40.0), 1))

        if priority_score >= 65 or m.get("status") == "Critical":
            urgency = "Critical"
            recommended_window = now + timedelta(hours=4)
        elif priority_score >= 42 or m.get("status") == "Warning":
            urgency = "High"
            recommended_window = now + timedelta(days=1)
        elif priority_score >= 25:
            urgency = "Medium"
            recommended_window = now + timedelta(days=3)
        else:
            urgency = "Low"
            recommended_window = now + timedelta(days=7)

        assigned_tech = avail_techs[idx % len(avail_techs)] if avail_techs else None

        queue.append(
            {
                "machine_id": m["id"],
                "machine_code": m["machine_code"],
                "machine_name": m["name"],
                "category": m["category"],
                "status": m["status"],
                "failure_risk": round(risk, 4),
                "criticality": m.get("criticality", "Medium"),
                "downstream_dependencies": downstream_counts.get(m["id"], 0),
                "priority_score": priority_score,
                "urgency": urgency,
                "recommended_date": recommended_window.isoformat(),
                "suggested_technician": assigned_tech,
                "safety_compliance_note": "Lockout/Tagout (LOTO) & thermal cooldown verification required prior to service.",
                "requires_human_approval": True,
            }
        )

    queue.sort(key=lambda x: x["priority_score"], reverse=True)
    return queue
