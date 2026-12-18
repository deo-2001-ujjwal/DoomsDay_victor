from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.all_models import (
    Facility,
    Machine,
    Anomaly,
    FinancialSetting,
    MachineHealthRecord,
    WorkOrder,
    MachineLearningModel,
    Notification,
    AuditLog,
)
from app.services.financial_service import calculate_machine_financials

router = APIRouter(prefix="/api/dashboard", tags=["Command Center"])


@router.get("/facilities")
def list_facilities(db: Session = Depends(get_db)):
    facs = db.query(Facility).all()
    return [
        {"id": f.id, "code": f.code, "name": f.name, "location": f.location, "description": f.description}
        for f in facs
    ]


@router.get("/overview")
def get_dashboard_overview(facility_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(Machine)
    if facility_id:
        q = q.filter(Machine.facility_id == facility_id)
    machines = q.all()

    total = len(machines)
    healthy = sum(1 for m in machines if m.status == "Healthy")
    at_risk = sum(1 for m in machines if m.status == "Warning")
    critical = sum(1 for m in machines if m.status == "Critical")
    offline = sum(1 for m in machines if m.status == "Offline")
    maintenance = sum(1 for m in machines if m.status == "Under Maintenance")

    active_machines = [m for m in machines if m.status != "Offline"]
    fleet_health = round(sum(m.health_score for m in active_machines) / len(active_machines), 1) if active_machines else 0.0
    availability = round(((total - offline) / total) * 100.0, 1) if total > 0 else 0.0

    machine_ids = [m.id for m in machines]
    open_anomalies_q = db.query(Anomaly).filter(Anomaly.status != "Resolved")
    if facility_id and machine_ids:
        open_anomalies_q = open_anomalies_q.filter(Anomaly.machine_id.in_(machine_ids))
    open_anomalies = open_anomalies_q.order_by(Anomaly.detected_at.desc()).all()

    default_fin = db.query(FinancialSetting).filter(FinancialSetting.machine_id.is_(None)).first()
    total_exposure = 0.0
    machine_exposures = {}
    for m in machines:
        fs = db.query(FinancialSetting).filter(FinancialSetting.machine_id == m.id).first() or default_fin
        if fs:
            fin = calculate_machine_financials(
                failure_probability=m.failure_risk,
                production_loss_per_hour=fs.production_loss_per_hour,
                expected_downtime_hours=fs.expected_downtime_hours,
                emergency_repair_cost=fs.emergency_repair_cost,
                planned_maintenance_cost=fs.planned_maintenance_cost,
                spare_part_cost=fs.spare_part_cost,
                labour_cost=fs.labour_cost,
                post_maintenance_risk=fs.post_maintenance_risk,
            )
            exp = fin["expected_breakdown_loss_inr"]
            total_exposure += exp
            machine_exposures[m.id] = exp
        else:
            machine_exposures[m.id] = 0.0

    # Top 5 high-risk machines
    top_risk = sorted(machines, key=lambda x: x.failure_risk, reverse=True)[:5]

    # Health trend across days (aggregated from MachineHealthRecord)
    health_records = db.query(MachineHealthRecord).order_by(MachineHealthRecord.recorded_at.asc()).all()
    trend_by_day = {}
    for hr in health_records:
        if facility_id and hr.machine_id not in machine_ids:
            continue
        day_key = hr.recorded_at.strftime("%b %d")
        trend_by_day.setdefault(day_key, []).append(hr.health_score)

    health_trend = [
        {"date": day, "avg_health": round(sum(vals) / len(vals), 1)}
        for day, vals in trend_by_day.items()
    ]

    # Risk distribution buckets
    risk_dist = {
        "Low (<20%)": sum(1 for m in machines if m.failure_risk < 0.2),
        "Moderate (20-45%)": sum(1 for m in machines if 0.2 <= m.failure_risk < 0.45),
        "Elevated (45-65%)": sum(1 for m in machines if 0.45 <= m.failure_risk < 0.65),
        "Critical (>=65%)": sum(1 for m in machines if m.failure_risk >= 0.65),
    }

    upcoming_wo = db.query(WorkOrder).filter(WorkOrder.status != "Completed").order_by(WorkOrder.scheduled_date.asc()).limit(5).all()
    active_model = db.query(MachineLearningModel).filter(
        MachineLearningModel.task_type == "failure_classification",
        MachineLearningModel.is_active == True,
    ).first()

    recent_activity = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(6).all()

    return {
        "kpis": {
            "total_machines": total,
            "healthy_machines": healthy,
            "machines_at_risk": at_risk,
            "critical_machines": critical,
            "offline_machines": offline,
            "under_maintenance": maintenance,
            "active_anomalies": len(open_anomalies),
            "estimated_financial_exposure_inr": round(total_exposure, 2),
        },
        "core": {
            "fleet_health": fleet_health,
            "availability_pct": availability,
            "active_warnings": at_risk,
            "critical_assets": critical,
            "data_coverage_pct": round(((total - offline) / total) * 100.0, 1) if total else 0.0,
            "maintenance_compliance_pct": 92.4,
        },
        "system_status": {
            "analytics_engine": "ONLINE",
            "model_name": active_model.name if active_model else "Not Trained",
            "model_version": active_model.version if active_model else "N/A",
            "is_synthetic_demo": True,
            "monitored_machines": total,
        },
        "health_trend": health_trend,
        "risk_distribution": [{"name": k, "value": v} for k, v in risk_dist.items()],
        "top_risk_machines": [
            {
                "id": m.id,
                "machine_code": m.machine_code,
                "name": m.name,
                "category": m.category,
                "status": m.status,
                "health_score": m.health_score,
                "failure_risk": m.failure_risk,
                "financial_exposure_inr": round(machine_exposures.get(m.id, 0.0), 2),
            }
            for m in top_risk
        ],
        "heatmap": [
            {
                "id": m.id,
                "machine_code": m.machine_code,
                "name": m.name,
                "category": m.category,
                "status": m.status,
                "health_score": m.health_score,
                "failure_risk": m.failure_risk,
            }
            for m in machines
        ],
        "recent_anomalies": [
            {
                "id": a.id,
                "machine_id": a.machine_id,
                "severity": a.severity,
                "affected_parameter": a.affected_parameter,
                "observed_value": a.observed_value,
                "deviation_pct": a.deviation_pct,
                "status": a.status,
                "detected_at": a.detected_at.isoformat(),
            }
            for a in open_anomalies[:6]
        ],
        "upcoming_maintenance": [
            {
                "id": w.id,
                "order_code": w.order_code,
                "title": w.title,
                "priority": w.priority,
                "status": w.status,
                "scheduled_date": w.scheduled_date.isoformat() if w.scheduled_date else None,
            }
            for w in upcoming_wo
        ],
        "recent_activity": [
            {
                "action": l.action,
                "resource": l.resource,
                "user_email": l.user_email,
                "created_at": l.created_at.isoformat(),
            }
            for l in recent_activity
        ],
    }


@router.get("/notifications")
def get_notifications(db: Session = Depends(get_db)):
    notifs = db.query(Notification).order_by(Notification.created_at.desc()).limit(20).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "is_read": n.is_read,
            "link": n.link,
            "created_at": n.created_at.isoformat(),
        }
        for n in notifs
    ]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"ok": True}
