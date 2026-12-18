"""
TITAN CORE — Deterministic + Optional Ollama AI Maintenance Copilot.
Retrieves live data from SQLAlchemy DB & trained ML artifacts.
Never fabricates machine readings, financial numbers, or maintenance records.
"""

import re
from typing import Dict, Any, List, Optional
import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.all_models import (
    Machine,
    MachineReading,
    Anomaly,
    FailurePrediction,
    MaintenanceRecord,
    MaintenanceDocument,
    FinancialSetting,
    DependencyConnection,
    Technician,
)
from app.services.financial_service import calculate_machine_financials
from app.services.scheduler_service import compute_maintenance_priority_queue


def _format_inr(amount: float) -> str:
    return f"₹{amount:,.0f}"


def answer_copilot_query(query: str, db: Session, use_ollama: bool = False) -> Dict[str, Any]:
    q = query.strip()
    ql = q.lower()

    machines = db.query(Machine).all()
    machine_map = {m.machine_code.upper(): m for m in machines}

    # Check if specific machine(s) mentioned
    mentioned_codes = re.findall(r"\b(M-\d{3,4})\b", q.upper())

    # 1. Compare two machines
    if ("compare" in ql or "vs" in ql) and len(mentioned_codes) >= 2:
        c1, c2 = mentioned_codes[0], mentioned_codes[1]
        m1, m2 = machine_map.get(c1), machine_map.get(c2)
        if not m1 or not m2:
            return {
                "answer": f"Data unavailable for one or both machines ({c1}, {c2}).",
                "sources": [],
                "data": None,
            }
        r1 = db.query(MachineReading).filter(MachineReading.machine_id == m1.id).order_by(MachineReading.timestamp.desc()).first()
        r2 = db.query(MachineReading).filter(MachineReading.machine_id == m2.id).order_by(MachineReading.timestamp.desc()).first()
        ans = (
            f"**Comparison: {m1.machine_code} ({m1.name}) vs {m2.machine_code} ({m2.name})**\n\n"
            f"- **Status:** {m1.status} vs {m2.status}\n"
            f"- **Health Score:** {m1.health_score:.1f}% vs {m2.health_score:.1f}%\n"
            f"- **Failure Risk:** {m1.failure_risk*100:.1f}% vs {m2.failure_risk*100:.1f}%\n"
        )
        if r1 and r2:
            ans += (
                f"- **Torque:** {r1.torque:.1f} Nm vs {r2.torque:.1f} Nm\n"
                f"- **Tool Wear:** {r1.tool_wear:.0f} min vs {r2.tool_wear:.0f} min\n"
                f"- **Process Temp:** {r1.process_temperature:.1f} K vs {r2.process_temperature:.1f} K\n"
            )
        return {"answer": ans, "sources": [f"Machine:{m1.machine_code}", f"Machine:{m2.machine_code}"], "data": None}

    # 2. Why is machine X critical / contributing factors
    if mentioned_codes and any(w in ql for w in ["why", "critical", "contributor", "factor", "explain", "status", "risk"]):
        code = mentioned_codes[0]
        m = machine_map.get(code)
        if not m:
            return {"answer": f"Machine {code} was not found in the database.", "sources": [], "data": None}
        pred = db.query(FailurePrediction).filter(FailurePrediction.machine_id == m.id).order_by(FailurePrediction.predicted_at.desc()).first()
        anoms = db.query(Anomaly).filter(Anomaly.machine_id == m.id, Anomaly.status != "Resolved").all()
        ans = f"**Diagnostic Summary for {m.machine_code} ({m.name})**\n\n"
        ans += f"- **Current Status:** {m.status} (Health: {m.health_score:.1f}%, Failure Risk: {m.failure_risk*100:.1f}%)\n"
        if pred and pred.contributing_factors:
            ans += f"- **Model Explanation ({pred.probable_category or 'General Risk'}):**\n"
            for cf in pred.contributing_factors[:4]:
                ans += f"  - {cf['feature']}: observed `{cf['observed_value']}` (baseline `{cf['baseline_value']}`, contribution `{cf['contribution']:+.3f}`)\n"
            ans += "\n*Note: Feature contributions are model explanations, not confirmed physical root causes.*\n"
        else:
            ans += "- No recent ML prediction record found for this machine.\n"
        if anoms:
            ans += f"\n- **Active Anomalies ({len(anoms)}):** " + "; ".join(f"{a.affected_parameter} ({a.severity}, dev {a.deviation_pct}%)" for a in anoms[:3])
        return {"answer": ans, "sources": [f"Machine:{m.machine_code}", "FailurePrediction", "Anomaly"], "data": None}

    # 3. Which machines are currently at risk?
    if "at risk" in ql or "critical" in ql or "risk" in ql and "financial" not in ql:
        at_risk = [m for m in machines if m.status in ("Critical", "Warning") or m.failure_risk >= 0.35]
        at_risk.sort(key=lambda x: x.failure_risk, reverse=True)
        if not at_risk:
            return {"answer": "All monitored machines are currently operating within healthy thresholds.", "sources": ["Machines"], "data": []}
        lines = [f"**Machines Currently at Risk ({len(at_risk)} total):**\n"]
        for m in at_risk[:8]:
            lines.append(f"- **{m.machine_code}** ({m.name}) — Status: **{m.status}**, Health: {m.health_score:.1f}%, Failure Risk: **{m.failure_risk*100:.1f}%**")
        return {"answer": "\n".join(lines), "sources": ["Machines"], "data": [{"machine_code": m.machine_code, "risk": m.failure_risk} for m in at_risk[:8]]}

    # 4. Which machine should receive maintenance first?
    if "maintenance first" in ql or "priority" in ql or "prioritize" in ql or "schedule" in ql:
        conns = [{"source_machine_id": c.source_machine_id, "target_machine_id": c.target_machine_id} for c in db.query(DependencyConnection).all()]
        techs = [{"id": t.id, "name": t.name, "availability": t.availability} for t in db.query(Technician).all()]
        m_dicts = [
            {
                "id": m.id,
                "machine_code": m.machine_code,
                "name": m.name,
                "category": m.category,
                "status": m.status,
                "failure_risk": m.failure_risk,
                "criticality": m.criticality,
            }
            for m in machines
        ]
        queue = compute_maintenance_priority_queue(m_dicts, conns, techs)
        top3 = queue[:3]
        lines = ["**Top Maintenance Priority Recommendations (Requires Human Approval):**\n"]
        for idx, item in enumerate(top3, start=1):
            tech_name = item["suggested_technician"]["name"] if item["suggested_technician"] else "Unassigned"
            lines.append(
                f"{idx}. **{item['machine_code']} ({item['machine_name']})** — Priority Score: **{item['priority_score']}/100** "
                f"| Urgency: {item['urgency']} | Risk: {item['failure_risk']*100:.1f}% | Suggested Tech: {tech_name}"
            )
        return {"answer": "\n".join(lines), "sources": ["MaintenancePriorityEngine", "DependencyGraph"], "data": top3}

    # 5. Financial exposure
    if "financial" in ql or "exposure" in ql or "cost" in ql or "inr" in ql or "money" in ql:
        default_fin = db.query(FinancialSetting).filter(FinancialSetting.machine_id.is_(None)).first()
        if not default_fin:
            return {"answer": "Financial settings are not configured yet.", "sources": [], "data": None}
        total_exp = 0.0
        total_savings = 0.0
        for m in machines:
            fs = db.query(FinancialSetting).filter(FinancialSetting.machine_id == m.id).first() or default_fin
            res = calculate_machine_financials(
                failure_probability=m.failure_risk,
                production_loss_per_hour=fs.production_loss_per_hour,
                expected_downtime_hours=fs.expected_downtime_hours,
                emergency_repair_cost=fs.emergency_repair_cost,
                planned_maintenance_cost=fs.planned_maintenance_cost,
                spare_part_cost=fs.spare_part_cost,
                labour_cost=fs.labour_cost,
                post_maintenance_risk=fs.post_maintenance_risk,
            )
            total_exp += res["expected_breakdown_loss_inr"]
            if res["expected_net_savings_inr"] > 0:
                total_savings += res["expected_net_savings_inr"]
        ans = (
            f"**Fleet Financial Exposure Summary (INR):**\n\n"
            f"- **Total Expected Breakdown Exposure:** {_format_inr(total_exp)}\n"
            f"- **Estimated Net Savings from Preventive Action:** {_format_inr(total_savings)}\n"
            f"- **Annual Maintenance Budget:** {_format_inr(default_fin.annual_budget_inr)}\n"
        )
        return {"answer": ans, "sources": ["FinancialSettings", "Machines"], "data": {"total_exposure_inr": total_exp}}

    # 6. Summarize today's anomalies
    if "anomal" in ql:
        open_anoms = db.query(Anomaly).filter(Anomaly.status != "Resolved").order_by(Anomaly.detected_at.desc()).all()
        if not open_anoms:
            return {"answer": "There are currently no unresolved anomalies in the system.", "sources": ["Anomalies"], "data": []}
        lines = [f"**Active Anomaly Summary ({len(open_anoms)} unresolved):**\n"]
        for a in open_anoms[:6]:
            m = db.query(Machine).filter(Machine.id == a.machine_id).first()
            code = m.machine_code if m else f"ID-{a.machine_id}"
            lines.append(f"- **{code}** | {a.severity} | {a.affected_parameter}: observed `{a.observed_value}` (dev {a.deviation_pct}%) — *{a.status}*")
        return {"answer": "\n".join(lines), "sources": ["Anomalies"], "data": None}

    # 7. Previous similar failures / maintenance history
    if "similar" in ql or "previous" in ql or "history" in ql:
        recs = db.query(MaintenanceRecord).order_by(MaintenanceRecord.maintenance_date.desc()).limit(5).all()
        if not recs:
            return {"answer": "No historical maintenance records are stored yet.", "sources": [], "data": None}
        lines = ["**Recent Historical Maintenance Incidents:**\n"]
        for r in recs:
            m = db.query(Machine).filter(Machine.id == r.machine_id).first()
            code = m.machine_code if m else f"ID-{r.machine_id}"
            lines.append(f"- **{code}** ({r.failure_category or r.maintenance_type}): {r.action_taken} — Downtime: {r.downtime_hours}h, Cost: {_format_inr(r.cost_inr)}")
        return {"answer": "\n".join(lines), "sources": ["MaintenanceRecords"], "data": None}

    # 8. Weekly maintenance report summary
    if "weekly" in ql or "report" in ql or "summary" in ql:
        total = len(machines)
        healthy = sum(1 for m in machines if m.status == "Healthy")
        warn = sum(1 for m in machines if m.status == "Warning")
        crit = sum(1 for m in machines if m.status == "Critical")
        open_anoms = db.query(Anomaly).filter(Anomaly.status != "Resolved").count()
        ans = (
            f"**Weekly Fleet Intelligence Summary:**\n\n"
            f"- **Monitored Assets:** {total} ({healthy} Healthy, {warn} Warning, {crit} Critical)\n"
            f"- **Open Anomalies:** {open_anoms}\n"
            f"- **Recommendation:** Navigate to **Reports** to download full PDF or Excel exports."
        )
        return {"answer": ans, "sources": ["Machines", "Anomalies"], "data": None}

    # 9. Maintenance Document Retrieval (manual / doc search)
    docs = db.query(MaintenanceDocument).all()
    if docs:
        keywords = [w for w in re.findall(r"[a-zA-Z]{4,}", ql) if w not in ("what", "which", "show", "about", "with", "from")]
        matched_docs = []
        for d in docs:
            excerpt = (d.raw_excerpt or "").lower()
            if any(k in excerpt or k in d.filename.lower() for k in keywords):
                matched_docs.append(d)
        if matched_docs:
            lines = ["**Retrieved Maintenance Document References:**\n"]
            sources = []
            for d in matched_docs[:3]:
                sources.append(f"Document:{d.filename}")
                lines.append(f"- **{d.filename}** (Confidence: {d.extraction_confidence*100:.0f}%): `{(d.raw_excerpt or '')[:220]}...`")
            return {"answer": "\n".join(lines), "sources": sources, "data": None}

    # 10. Optional local Ollama fallback if requested
    if use_ollama:
        try:
            resp = httpx.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json={"model": settings.OLLAMA_MODEL, "prompt": f"Industrial Predictive Maintenance Assistant. User asks: {q}", "stream": False},
                timeout=8.0,
            )
            if resp.status_code == 200:
                return {"answer": resp.json().get("response", "No response from Ollama."), "sources": ["Ollama Local LLM"], "data": None}
        except Exception:
            pass

    return {
        "answer": (
            "I am **TITAN CORE**, your deterministic industrial intelligence assistant. "
            "I can answer questions grounded in live database records, such as:\n"
            "- *Which machines are currently at risk?*\n"
            "- *Why is machine M-102 critical?*\n"
            "- *Which machine should receive maintenance first?*\n"
            "- *What is our estimated financial exposure?*\n"
            "- *Summarize today's anomalies*\n"
            "- *Compare machine M-101 and M-104*"
        ),
        "sources": ["TITAN CORE"],
        "data": None,
    }
