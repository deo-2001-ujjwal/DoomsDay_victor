from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.all_models import (
    Machine,
    MachineReading,
    FailurePrediction,
    Anomaly,
    MaintenanceRecord,
    FinancialSetting,
    MachineLearningModel,
    AuditLog,
)
from app.ml.predictor import predict_failure
from app.ml.similarity import find_similar_incidents
from app.services.financial_service import calculate_machine_financials

router = APIRouter(prefix="/api/machines", tags=["Machine Explorer"])


@router.get("")
def list_machines(
    status: Optional[str] = None,
    category: Optional[str] = None,
    facility_id: Optional[int] = None,
    min_risk: Optional[float] = None,
    max_risk: Optional[float] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Machine)
    if status and status != "All":
        q = q.filter(Machine.status == status)
    if category and category != "All":
        q = q.filter(Machine.category == category)
    if facility_id:
        q = q.filter(Machine.facility_id == facility_id)
    if min_risk is not None:
        q = q.filter(Machine.failure_risk >= min_risk)
    if max_risk is not None:
        q = q.filter(Machine.failure_risk <= max_risk)
    if search:
        s = f"%{search}%"
        q = q.filter((Machine.machine_code.ilike(s)) | (Machine.name.ilike(s)) | (Machine.category.ilike(s)))

    machines = q.order_by(Machine.machine_code.asc()).all()
    default_fin = db.query(FinancialSetting).filter(FinancialSetting.machine_id.is_(None)).first()

    out = []
    for m in machines:
        anom_count = db.query(Anomaly).filter(Anomaly.machine_id == m.id, Anomaly.status != "Resolved").count()
        fs = db.query(FinancialSetting).filter(FinancialSetting.machine_id == m.id).first() or default_fin
        exp = 0.0
        if fs:
            fin = calculate_machine_financials(
                m.failure_risk,
                fs.production_loss_per_hour,
                fs.expected_downtime_hours,
                fs.emergency_repair_cost,
                fs.planned_maintenance_cost,
                fs.spare_part_cost,
                fs.labour_cost,
                fs.post_maintenance_risk,
            )
            exp = fin["expected_breakdown_loss_inr"]

        out.append(
            {
                "id": m.id,
                "machine_code": m.machine_code,
                "name": m.name,
                "category": m.category,
                "machine_type": m.machine_type,
                "facility_id": m.facility_id,
                "status": m.status,
                "health_score": m.health_score,
                "failure_risk": m.failure_risk,
                "criticality": m.criticality,
                "active_anomalies": anom_count,
                "estimated_financial_exposure_inr": round(exp, 2),
                "is_synthetic": m.is_synthetic,
                "last_maintenance_date": m.last_maintenance_date.isoformat() if m.last_maintenance_date else None,
                "latest_data_timestamp": m.latest_data_timestamp.isoformat() if m.latest_data_timestamp else None,
            }
        )
    return out


@router.get("/{machine_code}")
def get_machine_detail(machine_code: str, db: Session = Depends(get_db)):
    m = db.query(Machine).filter(Machine.machine_code == machine_code).first()
    if not m:
        raise HTTPException(status_code=404, detail=f"Machine {machine_code} not found")

    readings = (
        db.query(MachineReading)
        .filter(MachineReading.machine_id == m.id)
        .order_by(MachineReading.timestamp.asc())
        .limit(50)
        .all()
    )
    latest_pred = (
        db.query(FailurePrediction)
        .filter(FailurePrediction.machine_id == m.id)
        .order_by(FailurePrediction.predicted_at.desc())
        .first()
    )
    anomalies = (
        db.query(Anomaly)
        .filter(Anomaly.machine_id == m.id)
        .order_by(Anomaly.detected_at.desc())
        .all()
    )
    maint_history = (
        db.query(MaintenanceRecord)
        .filter(MaintenanceRecord.machine_id == m.id)
        .order_by(MaintenanceRecord.maintenance_date.desc())
        .all()
    )

    default_fin = db.query(FinancialSetting).filter(FinancialSetting.machine_id.is_(None)).first()
    fs = db.query(FinancialSetting).filter(FinancialSetting.machine_id == m.id).first() or default_fin
    fin_impact = None
    if fs:
        fin_impact = calculate_machine_financials(
            m.failure_risk,
            fs.production_loss_per_hour,
            fs.expected_downtime_hours,
            fs.emergency_repair_cost,
            fs.planned_maintenance_cost,
            fs.spare_part_cost,
            fs.labour_cost,
            fs.post_maintenance_risk,
        )

    # Similar historical incidents based on latest reading
    similar_incidents = []
    if readings:
        latest_r = readings[-1]
        target_vec = {
            "air_temperature": latest_r.air_temperature,
            "process_temperature": latest_r.process_temperature,
            "rotational_speed": latest_r.rotational_speed,
            "torque": latest_r.torque,
            "tool_wear": latest_r.tool_wear,
        }
        all_maint = db.query(MaintenanceRecord).all()
        hist_pool = []
        for mr in all_maint:
            mr_machine = db.query(Machine).filter(Machine.id == mr.machine_id).first()
            mr_read = (
                db.query(MachineReading)
                .filter(MachineReading.machine_id == mr.machine_id)
                .order_by(MachineReading.timestamp.desc())
                .first()
            )
            if mr_read:
                hist_pool.append(
                    {
                        "id": mr.id,
                        "machine_code": mr_machine.machine_code if mr_machine else f"ID-{mr.machine_id}",
                        "machine_name": mr_machine.name if mr_machine else "Unknown",
                        "snapshot": {
                            "air_temperature": mr_read.air_temperature,
                            "process_temperature": mr_read.process_temperature,
                            "rotational_speed": mr_read.rotational_speed,
                            "torque": mr_read.torque,
                            "tool_wear": mr_read.tool_wear,
                        },
                        "symptoms": mr.symptoms,
                        "failure_category": mr.failure_category,
                        "action_taken": mr.action_taken,
                        "downtime_hours": mr.downtime_hours,
                        "cost_inr": mr.cost_inr,
                        "outcome": mr.outcome,
                        "maintenance_date": mr.maintenance_date.isoformat(),
                    }
                )
        similar_incidents = find_similar_incidents(target_vec, hist_pool, top_k=3)

    return {
        "machine": {
            "id": m.id,
            "machine_code": m.machine_code,
            "name": m.name,
            "category": m.category,
            "machine_type": m.machine_type,
            "facility_id": m.facility_id,
            "status": m.status,
            "health_score": m.health_score,
            "failure_risk": m.failure_risk,
            "criticality": m.criticality,
            "capacity_units_per_hr": m.capacity_units_per_hr,
            "hourly_revenue_inr": m.hourly_revenue_inr,
            "is_synthetic": m.is_synthetic,
            "last_maintenance_date": m.last_maintenance_date.isoformat() if m.last_maintenance_date else None,
            "latest_data_timestamp": m.latest_data_timestamp.isoformat() if m.latest_data_timestamp else None,
        },
        "readings": [
            {
                "timestamp": r.timestamp.isoformat(),
                "air_temperature": r.air_temperature,
                "process_temperature": r.process_temperature,
                "rotational_speed": r.rotational_speed,
                "torque": r.torque,
                "tool_wear": r.tool_wear,
                "production_load": r.production_load,
                "energy_consumption": r.energy_consumption,
                "vibration": r.vibration,
            }
            for r in readings
        ],
        "latest_prediction": {
            "failure_probability": latest_pred.failure_probability,
            "predicted_failure": latest_pred.predicted_failure,
            "probable_category": latest_pred.probable_category,
            "contributing_factors": latest_pred.contributing_factors,
            "predicted_at": latest_pred.predicted_at.isoformat(),
        }
        if latest_pred
        else None,
        "anomalies": [
            {
                "id": a.id,
                "severity": a.severity,
                "anomaly_type": a.anomaly_type,
                "affected_parameter": a.affected_parameter,
                "expected_range": a.expected_range,
                "observed_value": a.observed_value,
                "deviation_pct": a.deviation_pct,
                "status": a.status,
                "recommended_action": a.recommended_action,
                "detected_at": a.detected_at.isoformat(),
            }
            for a in anomalies
        ],
        "maintenance_history": [
            {
                "id": mr.id,
                "maintenance_date": mr.maintenance_date.isoformat(),
                "maintenance_type": mr.maintenance_type,
                "failure_category": mr.failure_category,
                "symptoms": mr.symptoms,
                "action_taken": mr.action_taken,
                "downtime_hours": mr.downtime_hours,
                "cost_inr": mr.cost_inr,
                "outcome": mr.outcome,
                "technician_name": mr.technician_name,
            }
            for mr in maint_history
        ],
        "similar_incidents": similar_incidents,
        "financial_impact": fin_impact,
    }


@router.post("/{machine_code}/predict")
def run_machine_prediction(machine_code: str, threshold: float = 0.5, db: Session = Depends(get_db)):
    m = db.query(Machine).filter(Machine.machine_code == machine_code).first()
    if not m:
        raise HTTPException(status_code=404, detail="Machine not found")

    latest_r = (
        db.query(MachineReading)
        .filter(MachineReading.machine_id == m.id)
        .order_by(MachineReading.timestamp.desc())
        .first()
    )
    if not latest_r:
        raise HTTPException(status_code=400, detail="No telemetry readings available for this machine")

    active_model = (
        db.query(MachineLearningModel)
        .filter(MachineLearningModel.task_type == "failure_classification", MachineLearningModel.is_active == True)
        .first()
    )
    if not active_model:
        raise HTTPException(status_code=400, detail="No active failure classification model available")

    params = {
        "Type": m.machine_type,
        "Air temperature [K]": latest_r.air_temperature,
        "Process temperature [K]": latest_r.process_temperature,
        "Rotational speed [rpm]": latest_r.rotational_speed,
        "Torque [Nm]": latest_r.torque,
        "Tool wear [min]": latest_r.tool_wear,
    }
    res = predict_failure(params, active_model.artifact_path, threshold=threshold)

    m.failure_risk = res["failure_probability"]
    m.health_score = round(max(10.0, min(99.5, (1.0 - res["failure_probability"]) * 100.0)), 1)
    if res["failure_probability"] >= 0.65:
        m.status = "Critical"
    elif res["failure_probability"] >= threshold:
        m.status = "Warning"
    else:
        m.status = "Healthy"

    pred = FailurePrediction(
        machine_id=m.id,
        model_id=active_model.id,
        failure_probability=res["failure_probability"],
        predicted_failure=res["predicted_failure"],
        probable_category=res["probable_category"],
        contributing_factors=res["contributing_factors"],
        input_snapshot=params,
        alert_threshold=threshold,
        is_synthetic=m.is_synthetic,
    )
    db.add(pred)
    db.add(AuditLog(action="RUN_ML_PREDICTION", resource=m.machine_code, details={"probability": res["failure_probability"]}))
    db.commit()
    return res
