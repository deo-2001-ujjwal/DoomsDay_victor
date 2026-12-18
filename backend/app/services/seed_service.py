"""
Database Seeding & Initial Model Training Service for TITAN AI.
Runs idempotently on startup when the database is empty.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.all_models import (
    User,
    Facility,
    Machine,
    MachineReading,
    MachineHealthRecord,
    FailurePrediction,
    Anomaly,
    MaintenanceRecord,
    WorkOrder,
    Technician,
    FinancialSetting,
    DependencyConnection,
    MachineLearningModel,
    ModelEvaluationMetric,
    Notification,
    AuditLog,
)
from app.ml.dataset_generator import generate_ai4i_sample_dataset, generate_cmapss_sample_dataset
from app.ml.trainer import train_ai4i_models, train_rul_model
from app.ml.predictor import predict_failure


def seed_database_and_models(db: Session):
    if db.query(User).count() > 0:
        return

    now = datetime.now(timezone.utc)
    rng = np.random.default_rng(42)

    # 1. Users (4 roles)
    users = [
        User(email="admin@titan-ai.local", full_name="Tony Stark (Admin)", hashed_password=get_password_hash("titan123"), role="Administrator"),
        User(email="engineer@titan-ai.local", full_name="Victor Von Doom (Engineer)", hashed_password=get_password_hash("titan123"), role="Maintenance Engineer"),
        User(email="manager@titan-ai.local", full_name="Pepper Potts (Plant Manager)", hashed_password=get_password_hash("titan123"), role="Plant Manager"),
        User(email="viewer@titan-ai.local", full_name="Bruce Banner (Viewer)", hashed_password=get_password_hash("titan123"), role="Viewer"),
    ]
    db.add_all(users)
    db.flush()

    # 2. Facilities
    fac1 = Facility(code="FAC-PUNE-01", name="Apex Precision Works", location="Pune, India", description="Primary CNC & Automated Assembly Line")
    fac2 = Facility(code="FAC-BLR-02", name="Latveria Heavy Robotics", location="Bengaluru, India", description="High-Torque Turbomachinery & Packaging")
    db.add_all([fac1, fac2])
    db.flush()

    # 3. Generate Sample Datasets & Train ML Models
    datasets_dir = Path(settings.DATASETS_DIR) / "sample"
    models_dir = Path(settings.MODELS_DIR)
    ai4i_path = datasets_dir / "ai4i_2020_sample.csv"
    cmapss_path = datasets_dir / "cmapss_sample.csv"

    if not ai4i_path.exists():
        generate_ai4i_sample_dataset(ai4i_path, n_rows=3000, seed=42)
    if not cmapss_path.exists():
        generate_cmapss_sample_dataset(cmapss_path, n_units=30, seed=42)

    trained_clf_results = train_ai4i_models(ai4i_path, models_dir, is_synthetic=True)
    rul_result = train_rul_model(cmapss_path, models_dir, is_synthetic=True)

    active_clf_model_id = None
    active_clf_artifact = None

    for res in trained_clf_results + [rul_result]:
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
                mae=met.get("mae"),
                rmse=met.get("rmse"),
                confusion_matrix=met.get("confusion_matrix"),
                extra_metrics=met.get("extra_metrics"),
            )
        )
        if res["task_type"] == "failure_classification" and res["is_active"]:
            active_clf_model_id = m_row.id
            active_clf_artifact = res["artifact_path"]

    # 4. Create 24 Machines across categories
    machine_specs = [
        ("M-101", "Raw Material Feeder A1", "Conveyor", "L", fac1.id, "High", 120, 32000, "healthy"),
        ("M-102", "5-Axis CNC Mill Alpha", "CNC", "H", fac1.id, "Critical", 95, 65000, "critical"),
        ("M-103", "Main Transfer Conveyor B1", "Conveyor", "M", fac1.id, "High", 140, 28000, "healthy"),
        ("M-104", "Hydraulic Press Pump P1", "Pump", "M", fac1.id, "High", 110, 40000, "warning"),
        ("M-105", "Primary Air Compressor C1", "Compressor", "H", fac1.id, "Critical", 130, 52000, "healthy"),
        ("M-106", "Laser Quality Inspector Q1", "Inspection", "L", fac1.id, "Medium", 150, 22000, "healthy"),
        ("M-107", "Automated Packaging Unit K1", "Packaging", "L", fac1.id, "Medium", 160, 24000, "healthy"),
        ("M-108", "Dispatch Gantry Drive D1", "Conveyor", "M", fac1.id, "Medium", 155, 20000, "healthy"),
        ("M-109", "Backup CNC Mill Beta", "CNC", "H", fac1.id, "High", 90, 55000, "healthy"),
        ("M-110", "Spindle Coolant Pump P2", "Pump", "L", fac1.id, "Medium", 100, 18000, "warning"),
        ("M-111", "High-Torque Servo Motor S1", "Motor", "M", fac1.id, "High", 115, 38000, "healthy"),
        ("M-112", "Auxiliary Compressor C2", "Compressor", "M", fac1.id, "Medium", 120, 30000, "offline"),
        ("M-113", "Precision Lathe L1", "CNC", "H", fac2.id, "Critical", 85, 60000, "critical"),
        ("M-114", "Heavy Induction Motor M2", "Motor", "H", fac2.id, "High", 110, 44000, "healthy"),
        ("M-115", "Centrifugal Slurry Pump P3", "Pump", "M", fac2.id, "High", 105, 36000, "warning"),
        ("M-116", "Screw Compressor C3", "Compressor", "H", fac2.id, "Critical", 125, 48000, "healthy"),
        ("M-117", "Robotic Arm Conveyor B2", "Conveyor", "M", fac2.id, "Medium", 135, 26000, "healthy"),
        ("M-118", "Optical Metrology Scanner Q2", "Inspection", "L", fac2.id, "Medium", 145, 21000, "healthy"),
        ("M-119", "Palletizer Packaging K2", "Packaging", "M", fac2.id, "Low", 160, 19000, "healthy"),
        ("M-120", "Thermal Vacuum Pump P4", "Pump", "H", fac2.id, "High", 95, 42000, "healthy"),
        ("M-121", "CNC Gear Hobber G1", "CNC", "H", fac2.id, "High", 80, 50000, "maintenance"),
        ("M-122", "Synchronous Drive Motor S2", "Motor", "M", fac2.id, "Medium", 110, 31000, "healthy"),
        ("M-123", "Line-B Backup Conveyor B3", "Conveyor", "L", fac2.id, "Low", 130, 17000, "healthy"),
        ("M-124", "Final Dispatch Shuttle D2", "Conveyor", "L", fac2.id, "Low", 150, 16000, "healthy"),
    ]

    machines: list[Machine] = []
    for code, name, cat, mtype, fid, crit, cap, rev, profile in machine_specs:
        m = Machine(
            machine_code=code,
            name=name,
            category=cat,
            machine_type=mtype,
            facility_id=fid,
            criticality=crit,
            capacity_units_per_hr=float(cap),
            hourly_revenue_inr=float(rev),
            is_synthetic=True,
            last_maintenance_date=now - timedelta(days=int(rng.integers(5, 45))),
            latest_data_timestamp=now,
        )
        db.add(m)
        db.flush()
        machines.append(m)

        # Generate 18 historical readings per machine
        for h_idx in range(18):
            ts = now - timedelta(hours=18 - h_idx)
            if profile == "critical" and h_idx >= 14:
                air_t = 303.2 + float(rng.normal(0, 0.3))
                proc_t = 311.5 + float(rng.normal(0, 0.4))
                rpm = 1320.0 + float(rng.normal(0, 25))
                torque = 64.5 + float(rng.normal(0, 2.0))
                wear = 212.0 + h_idx * 1.5
                vib = 1.15 + float(rng.normal(0, 0.05))
            elif profile == "warning" and h_idx >= 14:
                air_t = 301.5 + float(rng.normal(0, 0.4))
                proc_t = 311.0 + float(rng.normal(0, 0.4))
                rpm = 1430.0 + float(rng.normal(0, 30))
                torque = 53.0 + float(rng.normal(0, 2.0))
                wear = 175.0 + h_idx * 1.0
                vib = 0.78 + float(rng.normal(0, 0.04))
            else:
                air_t = 299.8 + float(rng.normal(0, 0.6))
                proc_t = 309.9 + float(rng.normal(0, 0.6))
                rpm = 1545.0 + float(rng.normal(0, 40))
                torque = 38.5 + float(rng.normal(0, 3.0))
                wear = 45.0 + h_idx * 1.2
                vib = 0.42 + float(rng.normal(0, 0.04))

            db.add(
                MachineReading(
                    machine_id=m.id,
                    timestamp=ts,
                    air_temperature=round(air_t, 2),
                    process_temperature=round(proc_t, 2),
                    rotational_speed=round(rpm, 1),
                    torque=round(torque, 2),
                    tool_wear=round(wear, 1),
                    operating_hours=round(1200.0 + h_idx, 1),
                    production_load=round(float(rng.uniform(68, 94)), 1),
                    energy_consumption=round(16.0 + torque * 0.22, 2),
                    vibration=round(vib, 3),
                    is_synthetic=True,
                )
            )

        # Run actual ML prediction on latest reading
        if profile == "offline":
            m.status = "Offline"
            m.health_score = 0.0
            m.failure_risk = 0.0
        elif profile == "maintenance":
            m.status = "Under Maintenance"
            m.health_score = 72.0
            m.failure_risk = 0.12
        elif active_clf_artifact:
            pred_res = predict_failure(
                {
                    "Type": mtype,
                    "Air temperature [K]": air_t,
                    "Process temperature [K]": proc_t,
                    "Rotational speed [rpm]": rpm,
                    "Torque [Nm]": torque,
                    "Tool wear [min]": wear,
                },
                artifact_path=active_clf_artifact,
                threshold=0.5,
            )
            prob = pred_res["failure_probability"]
            m.failure_risk = prob
            m.health_score = round(max(12.0, min(99.0, (1.0 - prob) * 100.0)), 1)
            if prob >= 0.65:
                m.status = "Critical"
            elif prob >= 0.35:
                m.status = "Warning"
            else:
                m.status = "Healthy"

            db.add(
                FailurePrediction(
                    machine_id=m.id,
                    model_id=active_clf_model_id,
                    predicted_at=now,
                    failure_probability=prob,
                    predicted_failure=pred_res["predicted_failure"],
                    probable_category=pred_res["probable_category"],
                    contributing_factors=pred_res["contributing_factors"],
                    input_snapshot={
                        "Type": mtype,
                        "Air temperature [K]": round(air_t, 2),
                        "Process temperature [K]": round(proc_t, 2),
                        "Rotational speed [rpm]": round(rpm, 1),
                        "Torque [Nm]": round(torque, 2),
                        "Tool wear [min]": round(wear, 1),
                    },
                    alert_threshold=0.5,
                    is_synthetic=True,
                )
            )

        # Health history points
        for d in range(7):
            h_val = min(99.0, max(15.0, m.health_score + float(rng.normal(0, 2.5)) + (6 - d) * (1.8 if profile in ("critical", "warning") else 0.1)))
            db.add(
                MachineHealthRecord(
                    machine_id=m.id,
                    recorded_at=now - timedelta(days=6 - d),
                    health_score=round(h_val, 1),
                    status=m.status,
                    is_synthetic=True,
                )
            )

    # 5. Seed Anomalies for critical/warning machines
    anomalies_seed = [
        (machines[1], "Critical", "Sudden Parameter Spike", "Torque", "30.1 – 49.9", 64.5, 61.3, 0.91, "Open", "Inspect CNC spindle bearings and reduce feed load immediately."),
        (machines[1], "High", "Gradual Drift / Deviation", "Tool Wear", "40.0 – 145.0", 236.0, 88.8, 0.84, "Open", "Schedule immediate carbide tool insert replacement."),
        (machines[12], "Critical", "Sudden Parameter Spike", "Process Temperature", "308.0 – 312.0", 316.4, 42.1, 0.88, "Acknowledged", "Verify coolant circulation pump and thermal dissipation fins."),
        (machines[3], "Medium", "Gradual Drift / Deviation", "Torque", "31.0 – 48.0", 53.2, 33.0, 0.67, "Open", "Check hydraulic pressure relief valve calibration."),
        (machines[9], "Medium", "Gradual Drift / Deviation", "Tool Wear", "35.0 – 130.0", 189.0, 45.4, 0.71, "Assigned", "Inspect impeller seal wear during next shift."),
    ]
    for m, sev, atype, param, erange, obs, dev, score, st, act in anomalies_seed:
        db.add(
            Anomaly(
                machine_id=m.id,
                detected_at=now - timedelta(hours=int(rng.integers(1, 12))),
                severity=sev,
                anomaly_type=atype,
                affected_parameter=param,
                expected_range=erange,
                observed_value=obs,
                deviation_pct=dev,
                anomaly_score=score,
                status=st,
                assigned_to="Victor Von Doom" if st == "Assigned" else None,
                recommended_action=act,
                is_synthetic=True,
            )
        )

    # 6. Seed Technicians
    techs = [
        Technician(name="Arjun Mehta", specialty="CNC & Spindle Systems", shift="Day", availability="Available", hourly_rate_inr=1400.0),
        Technician(name="Priya Nair", specialty="Hydraulics & Pumps", shift="Day", availability="Available", hourly_rate_inr=1250.0),
        Technician(name="Rohan Kulkarni", specialty="High-Torque Motors & Drives", shift="Night", availability="Available", hourly_rate_inr=1350.0),
        Technician(name="Sneha Iyer", specialty="Thermal & Compressor Systems", shift="Day", availability="On Assignment", hourly_rate_inr=1300.0),
    ]
    db.add_all(techs)
    db.flush()

    # 7. Seed Historical Maintenance Records
    maint_records = [
        (machines[1], now - timedelta(days=34), "Corrective", "Tool Wear Failure (TWF)", "High spindle torque & chatter at 220 min tool wear", "Replaced carbide end-mill assembly & recalibrated tool offset", 5.5, 42500.0, "Resolved", "Arjun Mehta"),
        (machines[12], now - timedelta(days=28), "Emergency", "Heat Dissipation Failure (HDF)", "Coolant flow drop caused process temp spike to 315K", "Flushed coolant heat exchanger & replaced thermostat valve", 9.0, 96000.0, "Resolved", "Sneha Iyer"),
        (machines[3], now - timedelta(days=19), "Preventive", "Overstrain Failure (OSF)", "Elevated hydraulic pump torque under peak load", "Replaced shaft coupling & topped up synthetic ISO VG 46 oil", 3.5, 24000.0, "Resolved", "Priya Nair"),
        (machines[4], now - timedelta(days=12), "Inspection", "Power Failure (PWF)", "Minor voltage sag on compressor drive", "Tightened busbar terminals & verified VFD harmonic filter", 2.0, 14500.0, "Resolved", "Rohan Kulkarni"),
    ]
    for m, mdate, mtype, fcat, symp, act, dt, cost, outc, tname in maint_records:
        db.add(
            MaintenanceRecord(
                machine_id=m.id,
                maintenance_date=mdate,
                maintenance_type=mtype,
                failure_category=fcat,
                symptoms=symp,
                action_taken=act,
                downtime_hours=dt,
                cost_inr=cost,
                outcome=outc,
                technician_name=tname,
            )
        )

    # 8. Seed Work Orders
    db.add_all(
        [
            WorkOrder(
                order_code="WO-2026-001",
                machine_id=machines[1].id,
                technician_id=techs[0].id,
                title="Emergency Spindle & Tooling Overhaul — M-102",
                description="Address critical torque spike (64.5 Nm) and tool wear (236 min) on 5-Axis CNC Mill Alpha.",
                priority="Critical",
                status="Pending Approval",
                scheduled_date=now + timedelta(hours=6),
                estimated_hours=4.5,
                estimated_cost_inr=38000.0,
                spare_parts_required="Carbide Tool Kit, Spindle Bearing Set",
                human_approved=False,
            ),
            WorkOrder(
                order_code="WO-2026-002",
                machine_id=machines[12].id,
                technician_id=techs[3].id,
                title="Thermal Cooling Loop Service — M-113",
                description="Inspect coolant manifold and recalibrate process temperature sensors.",
                priority="High",
                status="Approved",
                scheduled_date=now + timedelta(days=1),
                estimated_hours=3.0,
                estimated_cost_inr=22000.0,
                spare_parts_required="Thermal Valve Assembly",
                human_approved=True,
                approved_by="Tony Stark (Admin)",
            ),
        ]
    )

    # 9. Seed Financial Settings (Default + overrides)
    db.add(
        FinancialSetting(
            machine_id=None,
            currency="INR",
            production_loss_per_hour=45000.0,
            expected_downtime_hours=8.0,
            emergency_repair_cost=120000.0,
            planned_maintenance_cost=28000.0,
            spare_part_cost=18000.0,
            labour_cost=10000.0,
            post_maintenance_risk=0.05,
            annual_budget_inr=5000000.0,
        )
    )

    # 10. Seed Factory Dependency Graph (Line 1: M-101 -> M-103 -> M-102 -> M-106 -> M-107 -> M-108, with M-109 backup for M-102)
    deps = [
        (machines[0].id, machines[2].id, "primary", 100.0, 1),   # M-101 -> M-103
        (machines[2].id, machines[1].id, "primary", 70.0, 1),    # M-103 -> M-102
        (machines[2].id, machines[8].id, "backup", 30.0, 2),     # M-103 -> M-109 (Backup CNC)
        (machines[1].id, machines[5].id, "primary", 100.0, 1),   # M-102 -> M-106 (Inspection)
        (machines[8].id, machines[5].id, "backup", 100.0, 2),    # M-109 -> M-106 (Inspection)
        (machines[5].id, machines[6].id, "primary", 100.0, 1),   # M-106 -> M-107 (Packaging)
        (machines[6].id, machines[7].id, "primary", 100.0, 1),   # M-107 -> M-108 (Dispatch)
        (machines[4].id, machines[1].id, "primary", 100.0, 1),   # M-105 (Compressor) -> M-102
        (machines[3].id, machines[1].id, "parallel", 50.0, 2),   # M-104 (Pump) -> M-102
    ]
    for s_id, t_id, ctype, cap, prio in deps:
        db.add(
            DependencyConnection(
                source_machine_id=s_id,
                target_machine_id=t_id,
                connection_type=ctype,
                capacity_share_pct=cap,
                priority=prio,
                layout_name="Facility 1 Primary Production Line",
            )
        )

    # 11. Notifications & Audit Log
    db.add_all(
        [
            Notification(
                title="Critical Risk Detected: M-102",
                message="5-Axis CNC Mill Alpha shows elevated failure risk due to high torque and tool wear.",
                severity="Critical",
                link="/machines/M-102",
            ),
            Notification(
                title="ML Models Initialized",
                message="TITAN AI trained Logistic Regression, Random Forest, HistGradientBoosting, Isolation Forest & RUL models.",
                severity="Info",
                link="/model-performance",
            ),
        ]
    )
    db.add(
        AuditLog(
            user_email="system@titan-ai.local",
            action="SYSTEM_INITIALIZED",
            resource="Database & ML Engine",
            details={"machines_seeded": len(machines), "models_trained": len(trained_clf_results) + 1},
        )
    )
    db.commit()
