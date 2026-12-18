import asyncio
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.all_models import (
    Machine,
    Anomaly,
    WorkOrder,
    MaintenanceDocument,
    MachineLearningModel,
    ModelEvaluationMetric,
    AuditLog,
)
from app.services.copilot_service import answer_copilot_query
from app.services.document_service import extract_text_from_file, parse_maintenance_fields
from app.reports.generator import generate_pdf_report, generate_excel_report
from app.simulation.engine import simulator, SCENARIOS

router = APIRouter(prefix="/api/knowledge", tags=["Copilot, Docs, Reports & Simulation"])


# -------------------- AI COPILOT (TITAN CORE) --------------------
class CopilotQueryRequest(BaseModel):
    query: str
    use_ollama: bool = False


@router.post("/copilot")
def query_copilot(payload: CopilotQueryRequest, db: Session = Depends(get_db)):
    return answer_copilot_query(payload.query, db, use_ollama=payload.use_ollama)


# -------------------- MAINTENANCE DOCUMENTS --------------------
@router.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(MaintenanceDocument).order_by(MaintenanceDocument.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "file_type": d.file_type,
            "extracted_fields": d.extracted_fields,
            "extraction_confidence": d.extraction_confidence,
            "raw_excerpt": d.raw_excerpt,
            "review_status": d.review_status,
            "created_at": d.created_at.isoformat(),
        }
        for d in docs
    ]


@router.post("/documents/upload")
async def upload_maintenance_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = file.filename or "report.txt"
    ext = filename.split(".")[-1].lower()
    if ext not in ("txt", "pdf", "xlsx", "xls", "log", "md"):
        raise HTTPException(status_code=400, detail="Supported formats: PDF, TXT, XLSX, XLS, LOG, MD")

    docs_dir = Path(settings.DATASETS_DIR) / "raw" / "documents"
    docs_dir.mkdir(parents=True, exist_ok=True)
    save_path = docs_dir / filename
    save_path.write_bytes(await file.read())

    text = extract_text_from_file(save_path, ext)
    parsed = parse_maintenance_fields(text)

    doc = MaintenanceDocument(
        filename=filename,
        file_type=ext.upper(),
        extracted_fields=parsed["extracted_fields"],
        extraction_confidence=parsed["extraction_confidence"],
        raw_excerpt=parsed["raw_excerpt"],
        review_status="Pending Review",
    )
    db.add(doc)
    db.add(AuditLog(action="DOCUMENT_UPLOADED", resource=filename))
    db.commit()
    db.refresh(doc)
    return {
        "id": doc.id,
        "filename": doc.filename,
        "extracted_fields": doc.extracted_fields,
        "extraction_confidence": doc.extraction_confidence,
        "raw_excerpt": doc.raw_excerpt,
        "review_status": doc.review_status,
    }


@router.post("/documents/{doc_id}/review")
def review_document(doc_id: int, status: str = "Approved", db: Session = Depends(get_db)):
    doc = db.query(MaintenanceDocument).filter(MaintenanceDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    doc.review_status = status
    db.commit()
    return {"ok": True, "review_status": doc.review_status}


# -------------------- REPORTS (PDF & EXCEL) --------------------
@router.get("/reports/download")
def download_report(
    report_type: str = "factory_health",
    format: str = "pdf",
    machine_code: Optional[str] = None,
    db: Session = Depends(get_db),
):
    machines = db.query(Machine).order_by(Machine.machine_code.asc()).all()
    active_model = db.query(MachineLearningModel).filter(MachineLearningModel.task_type == "failure_classification", MachineLearningModel.is_active == True).first()
    model_info = f"{active_model.name} v{active_model.version}" if active_model else "TITAN-ML v1.0.0"

    if report_type == "machine_health" and machine_code:
        m = db.query(Machine).filter(Machine.machine_code == machine_code).first()
        if not m:
            raise HTTPException(status_code=404, detail="Machine not found")
        title = f"Machine Health Report — {m.machine_code}"
        summary = [
            f"Asset: {m.name} ({m.category}, Type {m.machine_type})",
            f"Current Status: {m.status} | Health Score: {m.health_score}% | Predicted Failure Risk: {m.failure_risk*100:.1f}%",
            f"Data Source: {'Synthetic Demonstration Data' if m.is_synthetic else 'Uploaded Industrial Dataset'}",
        ]
        headers = ["Metric", "Value"]
        rows = [
            ["Machine Code", m.machine_code],
            ["Status", m.status],
            ["Health Score", f"{m.health_score}%"],
            ["Failure Risk", f"{m.failure_risk*100:.1f}%"],
            ["Criticality", m.criticality],
            ["Capacity", f"{m.capacity_units_per_hr} units/hr"],
        ]
    elif report_type == "anomaly_report":
        title = "Active & Historical Anomaly Report"
        anoms = db.query(Anomaly).order_by(Anomaly.detected_at.desc()).all()
        summary = [f"Total Recorded Anomalies: {len(anoms)}", f"Open/Unresolved: {sum(1 for a in anoms if a.status != 'Resolved')}"]
        headers = ["ID", "Severity", "Parameter", "Observed", "Deviation %", "Status"]
        rows = [[a.id, a.severity, a.affected_parameter, a.observed_value, f"{a.deviation_pct}%", a.status] for a in anoms]
    elif report_type == "maintenance_schedule":
        title = "Maintenance Schedule & Work Orders"
        wos = db.query(WorkOrder).all()
        summary = [f"Total Work Orders: {len(wos)}", "All recommendations require human engineering approval."]
        headers = ["Code", "Title", "Priority", "Status", "Est. Cost (INR)"]
        rows = [[w.order_code, w.title, w.priority, w.status, f"₹{w.estimated_cost_inr:,.0f}"] for w in wos]
    elif report_type == "model_evaluation":
        title = "ML Model Evaluation & Governance Report"
        models = db.query(MachineLearningModel).all()
        summary = [f"Registered Models: {len(models)}", "All classification models trained with strict target-leakage removal."]
        headers = ["Model", "Algorithm", "Task", "F1", "ROC-AUC", "Active"]
        rows = []
        for mod in models:
            met = db.query(ModelEvaluationMetric).filter(ModelEvaluationMetric.model_id == mod.id).first()
            rows.append([mod.name, mod.algorithm, mod.task_type, met.f1_score if met else "-", met.roc_auc if met else "-", "Yes" if mod.is_active else "No"])
    else:
        title = "Factory Fleet Health & Risk Summary"
        healthy = sum(1 for m in machines if m.status == "Healthy")
        crit = sum(1 for m in machines if m.status == "Critical")
        summary = [
            f"Total Monitored Machines: {len(machines)} ({healthy} Healthy, {crit} Critical)",
            "All synthetic demonstration records are explicitly flagged.",
        ]
        headers = ["Code", "Name", "Category", "Status", "Health %", "Failure Risk %"]
        rows = [[m.machine_code, m.name, m.category, m.status, m.health_score, round(m.failure_risk * 100, 1)] for m in machines]

    if format.lower() == "xlsx":
        buf = generate_excel_report(report_type, title, summary, headers, rows, model_info=model_info)
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="titan_{report_type}.xlsx"'},
        )

    buf = generate_pdf_report(report_type, title, summary, headers, rows, model_info=model_info)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="titan_{report_type}.pdf"'},
    )


# -------------------- LIVE SIMULATION --------------------
@router.get("/simulation/state")
def get_simulation_state(db: Session = Depends(get_db)):
    if not simulator.machines_state:
        machines = [
            {"id": m.id, "machine_code": m.machine_code, "name": m.name, "category": m.category, "machine_type": m.machine_type}
            for m in db.query(Machine).all()
        ]
        simulator.initialize_from_machines(machines)
    return {
        "running": simulator.running,
        "paused": simulator.paused,
        "scenario": simulator.scenario,
        "available_scenarios": SCENARIOS,
        "speed_multiplier": simulator.speed_multiplier,
        "target_machine_code": simulator.target_machine_code,
        "seed": simulator.seed,
        "tick_count": simulator.tick_count,
        "is_synthetic": True,
    }


class SimControlRequest(BaseModel):
    action: str  # start, pause, reset, configure, inject_anomaly
    scenario: Optional[str] = None
    speed_multiplier: Optional[float] = None
    target_machine_code: Optional[str] = None
    seed: Optional[int] = None
    inject_parameter: Optional[str] = None
    inject_magnitude: Optional[float] = 1.45


@router.post("/simulation/control")
def control_simulation(payload: SimControlRequest, db: Session = Depends(get_db)):
    if not simulator.machines_state:
        machines = [
            {"id": m.id, "machine_code": m.machine_code, "name": m.name, "category": m.category, "machine_type": m.machine_type}
            for m in db.query(Machine).all()
        ]
        simulator.initialize_from_machines(machines)

    if payload.action == "start":
        simulator.running = True
        simulator.paused = False
    elif payload.action == "pause":
        simulator.paused = True
    elif payload.action == "reset":
        machines = [
            {"id": m.id, "machine_code": m.machine_code, "name": m.name, "category": m.category, "machine_type": m.machine_type}
            for m in db.query(Machine).all()
        ]
        simulator.reset(machines, seed=payload.seed)
    elif payload.action == "configure":
        if payload.scenario and payload.scenario in SCENARIOS:
            simulator.scenario = payload.scenario
        if payload.speed_multiplier:
            simulator.speed_multiplier = max(0.5, min(10.0, payload.speed_multiplier))
        if payload.target_machine_code is not None:
            simulator.target_machine_code = payload.target_machine_code
    elif payload.action == "inject_anomaly":
        code = payload.target_machine_code or "M-102"
        simulator.inject_anomaly(code, parameter=payload.inject_parameter or "torque", magnitude=payload.inject_magnitude or 1.45)

    return get_simulation_state(db)


@router.websocket("/ws/simulation")
async def simulation_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            if simulator.running and not simulator.paused:
                frame = simulator.step()
                await websocket.send_json(frame)
            await asyncio.sleep(max(0.2, 1.2 / max(0.5, simulator.speed_multiplier)))
    except WebSocketDisconnect:
        pass
