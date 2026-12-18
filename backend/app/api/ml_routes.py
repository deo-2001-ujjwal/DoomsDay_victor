from pathlib import Path
from typing import Dict, Any, Optional
import joblib
import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.all_models import (
    Machine,
    MachineReading,
    FailurePrediction,
    MachineLearningModel,
    ModelEvaluationMetric,
    SavedScenario,
    FinancialSetting,
    AuditLog,
)
from app.ml.predictor import predict_failure, load_model_bundle
from app.ml.trainer import train_ai4i_models, AI4I_ALL_FEATURES, CMAPSS_FEATURES
from app.services.financial_service import calculate_machine_financials

router = APIRouter(prefix="/api/ml", tags=["AI & Machine Learning"])


class PredictRequest(BaseModel):
    machine_type: str = "M"
    air_temperature: float = 300.0
    process_temperature: float = 310.0
    rotational_speed: float = 1500.0
    torque: float = 40.0
    tool_wear: float = 50.0
    threshold: float = 0.5
    model_id: Optional[int] = None


class SaveScenarioRequest(BaseModel):
    name: str
    machine_id: int
    parameters: Dict[str, Any]
    baseline_risk: float
    simulated_risk: float
    financial_impact_inr: float = 0.0


def _get_active_clf(db: Session, model_id: Optional[int] = None) -> MachineLearningModel:
    if model_id:
        m = db.query(MachineLearningModel).filter(MachineLearningModel.id == model_id).first()
        if m:
            return m
    m = (
        db.query(MachineLearningModel)
        .filter(MachineLearningModel.task_type == "failure_classification", MachineLearningModel.is_active == True)
        .first()
    )
    if not m:
        raise HTTPException(status_code=404, detail="No active failure classification model found.")
    return m


@router.post("/predict")
def run_ad_hoc_prediction(payload: PredictRequest, db: Session = Depends(get_db)):
    model = _get_active_clf(db, payload.model_id)
    params = {
        "Type": payload.machine_type,
        "Air temperature [K]": payload.air_temperature,
        "Process temperature [K]": payload.process_temperature,
        "Rotational speed [rpm]": payload.rotational_speed,
        "Torque [Nm]": payload.torque,
        "Tool wear [min]": payload.tool_wear,
    }
    try:
        return predict_failure(params, model.artifact_path, threshold=payload.threshold)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@router.get("/predictions")
def list_recent_predictions(limit: int = 30, db: Session = Depends(get_db)):
    preds = db.query(FailurePrediction).order_by(FailurePrediction.predicted_at.desc()).limit(limit).all()
    out = []
    for p in preds:
        m = db.query(Machine).filter(Machine.id == p.machine_id).first()
        out.append(
            {
                "id": p.id,
                "machine_id": p.machine_id,
                "machine_code": m.machine_code if m else f"ID-{p.machine_id}",
                "machine_name": m.name if m else "Unknown",
                "failure_probability": p.failure_probability,
                "predicted_failure": p.predicted_failure,
                "probable_category": p.probable_category,
                "contributing_factors": p.contributing_factors,
                "alert_threshold": p.alert_threshold,
                "is_synthetic": p.is_synthetic,
                "predicted_at": p.predicted_at.isoformat(),
            }
        )
    return out


@router.post("/what-if")
def what_if_simulation(payload: PredictRequest, machine_id: Optional[int] = None, db: Session = Depends(get_db)):
    model = _get_active_clf(db, payload.model_id)
    params = {
        "Type": payload.machine_type,
        "Air temperature [K]": payload.air_temperature,
        "Process temperature [K]": payload.process_temperature,
        "Rotational speed [rpm]": payload.rotational_speed,
        "Torque [Nm]": payload.torque,
        "Tool wear [min]": payload.tool_wear,
    }
    try:
        sim_res = predict_failure(params, model.artifact_path, threshold=payload.threshold)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

    # Financial estimate for simulated state
    default_fin = db.query(FinancialSetting).filter(FinancialSetting.machine_id.is_(None)).first()
    fs = (db.query(FinancialSetting).filter(FinancialSetting.machine_id == machine_id).first() if machine_id else None) or default_fin
    fin_est = None
    if fs:
        fin_est = calculate_machine_financials(
            failure_probability=sim_res["failure_probability"],
            production_loss_per_hour=fs.production_loss_per_hour,
            expected_downtime_hours=fs.expected_downtime_hours,
            emergency_repair_cost=fs.emergency_repair_cost,
            planned_maintenance_cost=fs.planned_maintenance_cost,
            spare_part_cost=fs.spare_part_cost,
            labour_cost=fs.labour_cost,
            post_maintenance_risk=fs.post_maintenance_risk,
            is_scenario_override=True,
        )

    return {
        **sim_res,
        "simulated_health_index": round(max(5.0, min(99.5, (1.0 - sim_res["failure_probability"]) * 100.0)), 1),
        "financial_estimate": fin_est,
        "disclaimer": "Scenario analysis estimates model responses. It does not establish the real-world effect of operational changes.",
    }


@router.get("/scenarios")
def list_saved_scenarios(db: Session = Depends(get_db)):
    rows = db.query(SavedScenario).order_by(SavedScenario.created_at.desc()).all()
    out = []
    for r in rows:
        m = db.query(Machine).filter(Machine.id == r.machine_id).first()
        out.append(
            {
                "id": r.id,
                "name": r.name,
                "machine_id": r.machine_id,
                "machine_code": m.machine_code if m else "Unknown",
                "parameters": r.parameters,
                "baseline_risk": r.baseline_risk,
                "simulated_risk": r.simulated_risk,
                "financial_impact_inr": r.financial_impact_inr,
                "created_at": r.created_at.isoformat(),
            }
        )
    return out


@router.post("/scenarios")
def save_scenario(payload: SaveScenarioRequest, db: Session = Depends(get_db)):
    sc = SavedScenario(**payload.model_dump())
    db.add(sc)
    db.commit()
    db.refresh(sc)
    return {"id": sc.id, "name": sc.name}


@router.delete("/scenarios/{scenario_id}")
def delete_scenario(scenario_id: int, db: Session = Depends(get_db)):
    sc = db.query(SavedScenario).filter(SavedScenario.id == scenario_id).first()
    if sc:
        db.delete(sc)
        db.commit()
    return {"ok": True}


@router.get("/xai/{machine_code}")
def get_explainable_ai(machine_code: str, db: Session = Depends(get_db)):
    m = db.query(Machine).filter(Machine.machine_code == machine_code).first()
    if not m:
        raise HTTPException(status_code=404, detail="Machine not found")

    latest_r = db.query(MachineReading).filter(MachineReading.machine_id == m.id).order_by(MachineReading.timestamp.desc()).first()
    if not latest_r:
        raise HTTPException(status_code=400, detail="No telemetry readings for machine")

    model = _get_active_clf(db)
    bundle = load_model_bundle(model.artifact_path)
    params = {
        "Type": m.machine_type,
        "Air temperature [K]": latest_r.air_temperature,
        "Process temperature [K]": latest_r.process_temperature,
        "Rotational speed [rpm]": latest_r.rotational_speed,
        "Torque [Nm]": latest_r.torque,
        "Tool wear [min]": latest_r.tool_wear,
    }
    local_res = predict_failure(params, model.artifact_path, threshold=0.5)

    # Global feature importance from trained model
    clf = bundle["pipeline"].named_steps["clf"]
    global_importance = []
    if hasattr(clf, "feature_importances_"):
        importances = clf.feature_importances_
        prep = bundle["pipeline"].named_steps["prep"]
        feat_names = list(prep.get_feature_names_out())
        for fn, imp in zip(feat_names, importances):
            clean_name = fn.replace("num__", "").replace("cat__", "")
            global_importance.append({"feature": clean_name, "importance": round(float(imp), 4)})
        global_importance.sort(key=lambda x: x["importance"], reverse=True)
    else:
        # Fallback permutation-style magnitude from feature_stats
        for f in AI4I_ALL_FEATURES:
            global_importance.append({"feature": f, "importance": round(1.0 / len(AI4I_ALL_FEATURES), 3)})

    return {
        "machine_code": m.machine_code,
        "machine_name": m.name,
        "model_name": model.name,
        "model_algorithm": model.algorithm,
        "failure_probability": local_res["failure_probability"],
        "probable_category": local_res["probable_category"],
        "local_contributions": local_res["contributing_factors"],
        "global_importance": global_importance,
        "feature_stats": bundle.get("feature_stats", {}),
        "disclaimer": "Feature contributions are model explanations, not confirmed physical root causes.",
    }


@router.get("/replay/units")
def list_replay_units():
    cmapss_path = Path(settings.DATASETS_DIR) / "sample" / "cmapss_sample.csv"
    if not cmapss_path.exists():
        return {"available": False, "units": []}
    df = pd.read_csv(cmapss_path)
    units = []
    for uid, grp in df.groupby("unit_id"):
        units.append(
            {
                "unit_id": int(uid),
                "total_cycles": int(grp["cycle"].max()),
                "is_synthetic": True,
            }
        )
    return {"available": True, "dataset": "cmapss_sample.csv (Synthetic Run-to-Failure Demo)", "units": units}


@router.get("/replay/unit/{unit_id}")
def get_replay_unit_data(unit_id: int, db: Session = Depends(get_db)):
    cmapss_path = Path(settings.DATASETS_DIR) / "sample" / "cmapss_sample.csv"
    if not cmapss_path.exists():
        raise HTTPException(status_code=404, detail="Run-to-failure dataset unavailable")
    df = pd.read_csv(cmapss_path)
    sub = df[df["unit_id"] == unit_id].sort_values("cycle")
    if sub.empty:
        raise HTTPException(status_code=404, detail=f"Unit {unit_id} not found")

    # Also predict RUL using the separate RUL regressor (no future leakage — row by row)
    rul_model = db.query(MachineLearningModel).filter(MachineLearningModel.task_type == "rul_regression", MachineLearningModel.is_active == True).first()
    pred_ruls = None
    if rul_model and Path(rul_model.artifact_path).exists():
        bundle = joblib.load(rul_model.artifact_path)
        pred_ruls = bundle["pipeline"].predict(sub[CMAPSS_FEATURES])

    records = []
    first_anomaly_cycle = None
    first_warning_cycle = None
    false_alarms = 0
    total_cycles = int(sub["cycle"].max())

    for idx, (_, row) in enumerate(sub.iterrows()):
        cyc = int(row["cycle"])
        health = float(row["true_health_index"])
        vib = float(row["sensor_vibration"])
        pred_rul = round(float(pred_ruls[idx]), 1) if pred_ruls is not None else None

        is_anom = vib > 0.68 or health < 82.0
        is_warn = health < 68.0
        if is_anom and first_anomaly_cycle is None:
            if cyc < total_cycles * 0.35:
                false_alarms += 1
            else:
                first_anomaly_cycle = cyc
        if is_warn and first_warning_cycle is None:
            first_warning_cycle = cyc

        records.append(
            {
                "cycle": cyc,
                "actual_rul_cycles": int(row["rul"]),
                "predicted_rul_cycles": pred_rul,
                "sensor_temp_inlet": float(row["sensor_temp_inlet"]),
                "sensor_temp_hpc": float(row["sensor_temp_hpc"]),
                "sensor_pressure_hpc": float(row["sensor_pressure_hpc"]),
                "sensor_core_rpm": float(row["sensor_core_rpm"]),
                "sensor_vibration": vib,
                "health_index": health,
                "anomaly_flag": is_anom,
                "warning_flag": is_warn,
            }
        )

    lead_time = (total_cycles - first_warning_cycle) if first_warning_cycle else 0
    return {
        "unit_id": unit_id,
        "total_cycles": total_cycles,
        "is_synthetic": True,
        "unit_label": "cycles",
        "summary": {
            "first_detected_anomaly_cycle": first_anomaly_cycle,
            "first_significant_warning_cycle": first_warning_cycle,
            "actual_failure_cycle": total_cycles,
            "advance_warning_cycles": lead_time,
            "false_alarms": false_alarms,
        },
        "records": records,
    }


@router.get("/models")
def list_ml_models(db: Session = Depends(get_db)):
    models = db.query(MachineLearningModel).order_by(MachineLearningModel.trained_at.desc()).all()
    out = []
    for m in models:
        met = db.query(ModelEvaluationMetric).filter(ModelEvaluationMetric.model_id == m.id).first()
        out.append(
            {
                "id": m.id,
                "name": m.name,
                "version": m.version,
                "algorithm": m.algorithm,
                "task_type": m.task_type,
                "dataset_name": m.dataset_name,
                "feature_schema": m.feature_schema,
                "is_active": m.is_active,
                "is_synthetic_data": m.is_synthetic_data,
                "trained_at": m.trained_at.isoformat(),
                "metrics": {
                    "precision": met.precision,
                    "recall": met.recall,
                    "f1_score": met.f1_score,
                    "roc_auc": met.roc_auc,
                    "pr_auc": met.pr_auc,
                    "false_positive_rate": met.false_positive_rate,
                    "brier_score": met.brier_score,
                    "mae": met.mae,
                    "rmse": met.rmse,
                    "confusion_matrix": met.confusion_matrix,
                    "extra_metrics": met.extra_metrics,
                }
                if met
                else None,
            }
        )
    return out


@router.post("/models/{model_id}/activate")
def activate_model(model_id: int, db: Session = Depends(get_db)):
    target = db.query(MachineLearningModel).filter(MachineLearningModel.id == model_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Model not found")
    siblings = db.query(MachineLearningModel).filter(MachineLearningModel.task_type == target.task_type).all()
    for s in siblings:
        s.is_active = s.id == target.id
    db.add(AuditLog(action="MODEL_ACTIVATED", resource=target.name))
    db.commit()
    return {"ok": True, "active_model": target.name}


@router.post("/retrain")
def retrain_models(db: Session = Depends(get_db)):
    ai4i_path = Path(settings.DATASETS_DIR) / "sample" / "ai4i_2020_sample.csv"
    if not ai4i_path.exists():
        raise HTTPException(status_code=404, detail="Training dataset not found")

    results = train_ai4i_models(ai4i_path, Path(settings.MODELS_DIR), is_synthetic=True)
    # Deactivate old failure_classification & anomaly_detection models
    for old in db.query(MachineLearningModel).filter(MachineLearningModel.task_type.in_(["failure_classification", "anomaly_detection"])).all():
        old.is_active = False

    for res in results:
        m_row = MachineLearningModel(
            name=res["name"],
            version=res["version"],
            algorithm=res["algorithm"],
            task_type=res["task_type"],
            dataset_name=res["dataset_name"],
            feature_schema=res["feature_schema"],
            artifact_path=res["artifact_path"],
            is_active=res["is_active"],
            is_synthetic_data=res["is_synthetic_data"],
        )
        db.add(m_row)
        db.flush()
        met = res.get("metrics", {})
        db.add(
            ModelEvaluationMetric(
                model_id=m_row.id,
                precision=met.get("precision"),
                recall=met.get("recall"),
                f1_score=met.get("f1_score"),
                roc_auc=met.get("roc_auc"),
                pr_auc=met.get("pr_auc"),
                false_positive_rate=met.get("false_positive_rate"),
                brier_score=met.get("brier_score"),
                confusion_matrix=met.get("confusion_matrix"),
                extra_metrics=met.get("extra_metrics"),
            )
        )
    db.add(AuditLog(action="MODELS_RETRAINED", resource="AI4I Pipeline"))
    db.commit()
    return {"status": "Retrained", "models_count": len(results)}
