from datetime import datetime, timezone
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.all_models import (
    Machine,
    MachineReading,
    Anomaly,
    TechnicianFeedback,
    DependencyConnection,
    FinancialSetting,
    WorkOrder,
    Technician,
    MaintenanceRecord,
    MachineLearningModel,
    AuditLog,
)
from app.ml.anomaly import detect_reading_anomalies
from app.services.dependency_service import simulate_dependency_failure
from app.services.financial_service import calculate_machine_financials
from app.services.scheduler_service import compute_maintenance_priority_queue

router = APIRouter(prefix="/api/ops", tags=["Operations & Planning"])


# -------------------- ANOMALIES --------------------
@router.get("/anomalies")
def list_anomalies(status: Optional[str] = None, severity: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Anomaly)
    if status and status != "All":
        q = q.filter(Anomaly.status == status)
    if severity and severity != "All":
        q = q.filter(Anomaly.severity == severity)
    rows = q.order_by(Anomaly.detected_at.desc()).all()
    out = []
    for a in rows:
        m = db.query(Machine).filter(Machine.id == a.machine_id).first()
        out.append(
            {
                "id": a.id,
                "machine_id": a.machine_id,
                "machine_code": m.machine_code if m else f"ID-{a.machine_id}",
                "machine_name": m.name if m else "Unknown",
                "severity": a.severity,
                "anomaly_type": a.anomaly_type,
                "affected_parameter": a.affected_parameter,
                "expected_range": a.expected_range,
                "observed_value": a.observed_value,
                "deviation_pct": a.deviation_pct,
                "anomaly_score": a.anomaly_score,
                "status": a.status,
                "assigned_to": a.assigned_to,
                "recommended_action": a.recommended_action,
                "is_synthetic": a.is_synthetic,
                "detected_at": a.detected_at.isoformat(),
            }
        )
    return out


class AnomalyActionRequest(BaseModel):
    action: str  # acknowledge, assign, resolve
    assigned_to: Optional[str] = None
    feedback_accurate: Optional[bool] = None
    feedback_notes: Optional[str] = None


@router.post("/anomalies/{anomaly_id}/action")
def update_anomaly_status(anomaly_id: int, payload: AnomalyActionRequest, db: Session = Depends(get_db)):
    a = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Anomaly not found")
    if payload.action == "acknowledge":
        a.status = "Acknowledged"
    elif payload.action == "assign":
        a.status = "Assigned"
        a.assigned_to = payload.assigned_to or "Maintenance Team"
    elif payload.action == "resolve":
        a.status = "Resolved"
    if payload.feedback_accurate is not None:
        db.add(
            TechnicianFeedback(
                anomaly_id=a.id,
                is_accurate=payload.feedback_accurate,
                notes=payload.feedback_notes,
                submitted_by=payload.assigned_to or "Engineer",
            )
        )
    db.add(AuditLog(action=f"ANOMALY_{payload.action.upper()}", resource=f"Anomaly-{a.id}"))
    db.commit()
    return {"ok": True, "status": a.status}


@router.post("/anomalies/scan")
def run_fleet_anomaly_scan(db: Session = Depends(get_db)):
    iso_model = db.query(MachineLearningModel).filter(MachineLearningModel.task_type == "anomaly_detection", MachineLearningModel.is_active == True).first()
    iso_path = iso_model.artifact_path if iso_model else None

    machines = db.query(Machine).filter(Machine.status != "Offline").all()
    new_count = 0
    for m in machines:
        readings = db.query(MachineReading).filter(MachineReading.machine_id == m.id).order_by(MachineReading.timestamp.asc()).all()
        if len(readings) < 6:
            continue
        latest = readings[-1]
        history = [
            {
                "air_temperature": r.air_temperature,
                "process_temperature": r.process_temperature,
                "rotational_speed": r.rotational_speed,
                "torque": r.torque,
                "tool_wear": r.tool_wear,
            }
            for r in readings[:-1]
        ]
        latest_dict = {
            "air_temperature": latest.air_temperature,
            "process_temperature": latest.process_temperature,
            "rotational_speed": latest.rotational_speed,
            "torque": latest.torque,
            "tool_wear": latest.tool_wear,
        }
        detected = detect_reading_anomalies(latest_dict, history, iso_artifact_path=iso_path)
        for d in detected:
            # Avoid duplicate unresolved alerts for same machine + parameter
            exists = (
                db.query(Anomaly)
                .filter(
                    Anomaly.machine_id == m.id,
                    Anomaly.affected_parameter == d["affected_parameter"],
                    Anomaly.status != "Resolved",
                )
                .first()
            )
            if not exists:
                db.add(Anomaly(machine_id=m.id, is_synthetic=m.is_synthetic, **d))
                new_count += 1
    db.commit()
    return {"scanned_machines": len(machines), "new_anomalies_detected": new_count}


# -------------------- DEPENDENCY MAP --------------------
@router.get("/dependencies")
def get_dependency_map(db: Session = Depends(get_db)):
    machines = db.query(Machine).all()
    conns = db.query(DependencyConnection).all()
    return {
        "machines": [
            {
                "id": m.id,
                "machine_code": m.machine_code,
                "name": m.name,
                "category": m.category,
                "status": m.status,
                "health_score": m.health_score,
                "failure_risk": m.failure_risk,
                "capacity_units_per_hr": m.capacity_units_per_hr,
                "hourly_revenue_inr": m.hourly_revenue_inr,
            }
            for m in machines
        ],
        "connections": [
            {
                "id": c.id,
                "source_machine_id": c.source_machine_id,
                "target_machine_id": c.target_machine_id,
                "connection_type": c.connection_type,
                "capacity_share_pct": c.capacity_share_pct,
                "priority": c.priority,
                "layout_name": c.layout_name,
            }
            for c in conns
        ],
    }


class DependencyConnectionCreate(BaseModel):
    source_machine_id: int
    target_machine_id: int
    connection_type: str = "primary"
    capacity_share_pct: float = 100.0
    priority: int = 1


@router.post("/dependencies")
def add_dependency_connection(payload: DependencyConnectionCreate, db: Session = Depends(get_db)):
    if payload.source_machine_id == payload.target_machine_id:
        raise HTTPException(status_code=400, detail="Source and target machine cannot be the same")
    conn = DependencyConnection(**payload.model_dump())
    db.add(conn)
    db.commit()
    db.refresh(conn)
    return {"id": conn.id}


@router.delete("/dependencies/{conn_id}")
def delete_dependency_connection(conn_id: int, db: Session = Depends(get_db)):
    c = db.query(DependencyConnection).filter(DependencyConnection.id == conn_id).first()
    if c:
        db.delete(c)
        db.commit()
    return {"ok": True}


@router.post("/dependencies/simulate-failure/{machine_id}")
def simulate_dep_failure(machine_id: int, downtime_hours: float = 8.0, db: Session = Depends(get_db)):
    machines = [
        {
            "id": m.id,
            "machine_code": m.machine_code,
            "name": m.name,
            "capacity_units_per_hr": m.capacity_units_per_hr,
            "hourly_revenue_inr": m.hourly_revenue_inr,
        }
        for m in db.query(Machine).all()
    ]
    conns = [
        {
            "id": c.id,
            "source_machine_id": c.source_machine_id,
            "target_machine_id": c.target_machine_id,
            "connection_type": c.connection_type,
            "capacity_share_pct": c.capacity_share_pct,
            "priority": c.priority,
        }
        for c in db.query(DependencyConnection).all()
    ]
    try:
        return simulate_dependency_failure(machine_id, machines, conns, downtime_hours=downtime_hours)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))


# -------------------- FINANCIAL INTELLIGENCE --------------------
@router.get("/financial/overview")
def get_financial_overview(db: Session = Depends(get_db)):
    default_fin = db.query(FinancialSetting).filter(FinancialSetting.machine_id.is_(None)).first()
    if not default_fin:
        raise HTTPException(status_code=404, detail="Default financial settings not found")

    machines = db.query(Machine).all()
    breakdown = []
    total_exposure = 0.0
    total_planned = 0.0
    total_net_savings = 0.0
    total_delay_cost = 0.0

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
        total_exposure += res["expected_breakdown_loss_inr"]
        total_planned += res["total_planned_maintenance_cost_inr"]
        if res["expected_net_savings_inr"] > 0:
            total_net_savings += res["expected_net_savings_inr"]
        total_delay_cost += res["cost_of_delayed_maintenance_inr"]
        breakdown.append(
            {
                "machine_id": m.id,
                "machine_code": m.machine_code,
                "machine_name": m.name,
                "status": m.status,
                **res,
            }
        )

    breakdown.sort(key=lambda x: x["expected_breakdown_loss_inr"], reverse=True)
    spent_ytd = sum(mr.cost_inr for mr in db.query(MaintenanceRecord).all())

    return {
        "currency": "INR",
        "settings": {
            "production_loss_per_hour": default_fin.production_loss_per_hour,
            "expected_downtime_hours": default_fin.expected_downtime_hours,
            "emergency_repair_cost": default_fin.emergency_repair_cost,
            "planned_maintenance_cost": default_fin.planned_maintenance_cost,
            "spare_part_cost": default_fin.spare_part_cost,
            "labour_cost": default_fin.labour_cost,
            "post_maintenance_risk": default_fin.post_maintenance_risk,
            "annual_budget_inr": default_fin.annual_budget_inr,
        },
        "summary": {
            "total_financial_exposure_inr": round(total_exposure, 2),
            "estimated_maintenance_expenditure_inr": round(total_planned, 2),
            "potential_net_savings_inr": round(total_net_savings, 2),
            "cost_of_delayed_maintenance_inr": round(total_delay_cost, 2),
            "budget_utilized_ytd_inr": round(spent_ytd, 2),
            "budget_utilization_pct": round((spent_ytd / max(1.0, default_fin.annual_budget_inr)) * 100.0, 1),
        },
        "machines": breakdown,
    }


class FinancialCalculatorRequest(BaseModel):
    failure_probability: float
    production_loss_per_hour: float
    expected_downtime_hours: float
    emergency_repair_cost: float
    planned_maintenance_cost: float
    spare_part_cost: float
    labour_cost: float
    post_maintenance_risk: float
    save_as_default: bool = False


@router.post("/financial/calculate")
def calculate_custom_financials(payload: FinancialCalculatorRequest, db: Session = Depends(get_db)):
    if payload.save_as_default:
        df = db.query(FinancialSetting).filter(FinancialSetting.machine_id.is_(None)).first()
        if df:
            df.production_loss_per_hour = payload.production_loss_per_hour
            df.expected_downtime_hours = payload.expected_downtime_hours
            df.emergency_repair_cost = payload.emergency_repair_cost
            df.planned_maintenance_cost = payload.planned_maintenance_cost
            df.spare_part_cost = payload.spare_part_cost
            df.labour_cost = payload.labour_cost
            df.post_maintenance_risk = payload.post_maintenance_risk
            db.commit()
    return calculate_machine_financials(
        failure_probability=payload.failure_probability,
        production_loss_per_hour=payload.production_loss_per_hour,
        expected_downtime_hours=payload.expected_downtime_hours,
        emergency_repair_cost=payload.emergency_repair_cost,
        planned_maintenance_cost=payload.planned_maintenance_cost,
        spare_part_cost=payload.spare_part_cost,
        labour_cost=payload.labour_cost,
        post_maintenance_risk=payload.post_maintenance_risk,
        is_scenario_override=True,
    )


# -------------------- MAINTENANCE PLANNER & WORK ORDERS --------------------
@router.get("/maintenance/priority-queue")
def get_priority_queue(db: Session = Depends(get_db)):
    machines = [
        {
            "id": m.id,
            "machine_code": m.machine_code,
            "name": m.name,
            "category": m.category,
            "status": m.status,
            "failure_risk": m.failure_risk,
            "criticality": m.criticality,
        }
        for m in db.query(Machine).all()
    ]
    conns = [{"source_machine_id": c.source_machine_id, "target_machine_id": c.target_machine_id} for c in db.query(DependencyConnection).all()]
    techs = [{"id": t.id, "name": t.name, "specialty": t.specialty, "availability": t.availability} for t in db.query(Technician).all()]
    return compute_maintenance_priority_queue(machines, conns, techs)


@router.get("/work-orders")
def list_work_orders(db: Session = Depends(get_db)):
    orders = db.query(WorkOrder).order_by(WorkOrder.created_at.desc()).all()
    out = []
    for w in orders:
        m = db.query(Machine).filter(Machine.id == w.machine_id).first()
        t = db.query(Technician).filter(Technician.id == w.technician_id).first() if w.technician_id else None
        out.append(
            {
                "id": w.id,
                "order_code": w.order_code,
                "machine_id": w.machine_id,
                "machine_code": m.machine_code if m else "Unknown",
                "machine_name": m.name if m else "Unknown",
                "technician_id": w.technician_id,
                "technician_name": t.name if t else "Unassigned",
                "title": w.title,
                "description": w.description,
                "priority": w.priority,
                "status": w.status,
                "scheduled_date": w.scheduled_date.isoformat() if w.scheduled_date else None,
                "estimated_hours": w.estimated_hours,
                "estimated_cost_inr": w.estimated_cost_inr,
                "spare_parts_required": w.spare_parts_required,
                "human_approved": w.human_approved,
                "approved_by": w.approved_by,
                "created_at": w.created_at.isoformat(),
            }
        )
    return out


class WorkOrderCreate(BaseModel):
    machine_id: int
    technician_id: Optional[int] = None
    title: str
    description: str
    priority: str = "High"
    scheduled_date: Optional[str] = None
    estimated_hours: float = 4.0
    estimated_cost_inr: float = 20000.0
    spare_parts_required: Optional[str] = None


@router.post("/work-orders")
def create_work_order(payload: WorkOrderCreate, db: Session = Depends(get_db)):
    count = db.query(WorkOrder).count() + 1
    sched = datetime.fromisoformat(payload.scheduled_date) if payload.scheduled_date else datetime.now(timezone.utc)
    wo = WorkOrder(
        order_code=f"WO-2026-{count:03d}",
        machine_id=payload.machine_id,
        technician_id=payload.technician_id,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        status="Pending Approval",
        scheduled_date=sched,
        estimated_hours=payload.estimated_hours,
        estimated_cost_inr=payload.estimated_cost_inr,
        spare_parts_required=payload.spare_parts_required,
        human_approved=False,
    )
    db.add(wo)
    db.add(AuditLog(action="WORK_ORDER_CREATED", resource=wo.order_code))
    db.commit()
    db.refresh(wo)
    return {"id": wo.id, "order_code": wo.order_code}


class WorkOrderStatusUpdate(BaseModel):
    status: str
    approved_by: Optional[str] = None


@router.post("/work-orders/{wo_id}/status")
def update_work_order_status(wo_id: int, payload: WorkOrderStatusUpdate, db: Session = Depends(get_db)):
    wo = db.query(WorkOrder).filter(WorkOrder.id == wo_id).first()
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")
    wo.status = payload.status
    if payload.status == "Approved":
        wo.human_approved = True
        wo.approved_by = payload.approved_by or "Authorized Engineer"
    db.add(AuditLog(action="WORK_ORDER_UPDATED", resource=wo.order_code, details={"status": payload.status}))
    db.commit()
    return {"ok": True, "status": wo.status, "human_approved": wo.human_approved}


@router.get("/technicians")
def list_technicians(db: Session = Depends(get_db)):
    return [
        {
            "id": t.id,
            "name": t.name,
            "specialty": t.specialty,
            "shift": t.shift,
            "availability": t.availability,
            "hourly_rate_inr": t.hourly_rate_inr,
        }
        for t in db.query(Technician).all()
    ]
