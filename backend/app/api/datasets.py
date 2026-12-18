import io
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.all_models import (
    UploadedDataset,
    DatasetColumnMapping,
    Machine,
    MachineReading,
    Facility,
    AuditLog,
)

router = APIRouter(prefix="/api/datasets", tags=["Data Center"])

STANDARD_FIELD_ALIASES = {
    "machine_id": ["udi", "product id", "machine_id", "machine id", "unit_id", "asset_id"],
    "timestamp": ["timestamp", "date", "time", "datetime", "recorded_at"],
    "machine_type": ["type", "machine type", "category"],
    "air_temperature": ["air temperature [k]", "air_temperature", "air temp", "air_temp"],
    "process_temperature": ["process temperature [k]", "process_temperature", "process temp", "process_temp"],
    "rotational_speed": ["rotational speed [rpm]", "rotational_speed", "rpm", "speed"],
    "torque": ["torque [nm]", "torque"],
    "tool_wear": ["tool wear [min]", "tool_wear", "wear"],
    "vibration": ["vibration", "sensor_vibration"],
    "production_load": ["production_load", "load"],
    "energy_consumption": ["energy_consumption", "power", "energy"],
    "failure_status": ["machine failure", "failure", "failure_status"],
}


def _suggest_mapping(col_name: str) -> str | None:
    cl = col_name.strip().lower()
    for target, aliases in STANDARD_FIELD_ALIASES.items():
        if cl in aliases or any(a in cl for a in aliases):
            return target
    return None


def _compute_compatibility(mapped_fields: set) -> Dict[str, Any]:
    ai4i_req = {"machine_type", "air_temperature", "process_temperature", "rotational_speed", "torque", "tool_wear"}
    missing_ai4i = sorted(list(ai4i_req - mapped_fields))
    supported = []
    if not missing_ai4i:
        supported.append("AI4I Failure Classification & XAI")
    if {"torque", "rotational_speed"} & mapped_fields or {"air_temperature", "process_temperature"} & mapped_fields:
        supported.append("Statistical Anomaly Detection")
    if "vibration" in mapped_fields:
        supported.append("Vibration Trend Analysis")
    if "timestamp" in mapped_fields:
        supported.append("Chronological Time-Series Replay")
    return {
        "supported_analyses": supported,
        "ai4i_compatible": len(missing_ai4i) == 0,
        "missing_ai4i_features": missing_ai4i,
        "note": "Missing features are never silently fabricated.",
    }


@router.get("")
def list_datasets(db: Session = Depends(get_db)):
    ds = db.query(UploadedDataset).order_by(UploadedDataset.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "filename": d.filename,
            "file_format": d.file_format,
            "row_count": d.row_count,
            "column_count": d.column_count,
            "quality_score": d.quality_score,
            "missing_count": d.missing_count,
            "duplicate_count": d.duplicate_count,
            "supported_analyses": d.supported_analyses,
            "compatibility_report": d.compatibility_report,
            "is_synthetic": d.is_synthetic,
            "status": d.status,
            "created_at": d.created_at.isoformat(),
        }
        for d in ds
    ]


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = file.filename or "dataset.csv"
    ext = filename.split(".")[-1].lower()
    raw = await file.read()

    try:
        if ext == "csv":
            df = pd.read_csv(io.BytesIO(raw))
        elif ext in ("xlsx", "xls"):
            df = pd.read_excel(io.BytesIO(raw))
        elif ext == "json":
            df = pd.read_json(io.BytesIO(raw))
        else:
            raise HTTPException(status_code=400, detail="Unsupported format. Use CSV, XLSX, or JSON.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {exc}")

    # Save raw file
    raw_dir = Path(settings.DATASETS_DIR) / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    save_path = raw_dir / filename
    save_path.write_bytes(raw)

    row_count = int(len(df))
    col_count = int(len(df.columns))
    missing_count = int(df.isna().sum().sum())
    dup_count = int(df.duplicated().sum())

    total_cells = max(1, row_count * col_count)
    completeness = 1.0 - (missing_count / total_cells)
    uniqueness = 1.0 - (dup_count / max(1, row_count))
    quality_score = round((completeness * 0.7 + uniqueness * 0.3) * 100.0, 1)

    mappings = []
    mapped_set = set()
    for col in df.columns:
        suggested = _suggest_mapping(str(col))
        if suggested:
            mapped_set.add(suggested)
        mappings.append(
            {
                "source_column": str(col),
                "target_field": suggested,
                "detected_dtype": str(df[col].dtype),
                "confidence": 0.95 if suggested else 0.0,
            }
        )

    compat = _compute_compatibility(mapped_set)

    ds = UploadedDataset(
        name=filename.rsplit(".", 1)[0],
        filename=filename,
        file_format=ext.upper(),
        row_count=row_count,
        column_count=col_count,
        quality_score=quality_score,
        missing_count=missing_count,
        duplicate_count=dup_count,
        supported_analyses=compat["supported_analyses"],
        compatibility_report=compat,
        is_synthetic=False,
        status="Uploaded",
    )
    db.add(ds)
    db.flush()

    for m in mappings:
        db.add(DatasetColumnMapping(dataset_id=ds.id, **m))

    db.add(AuditLog(action="DATASET_UPLOADED", resource=filename, details={"rows": row_count, "quality": quality_score}))
    db.commit()

    preview = df.head(10).fillna("").to_dict(orient="records")
    return {
        "dataset_id": ds.id,
        "filename": filename,
        "row_count": row_count,
        "column_count": col_count,
        "quality_score": quality_score,
        "missing_count": missing_count,
        "duplicate_count": dup_count,
        "mappings": mappings,
        "compatibility_report": compat,
        "preview": preview,
    }


class ConfirmMappingRequest(BaseModel):
    mappings: Dict[str, str | None]


@router.post("/{dataset_id}/confirm")
def confirm_dataset_processing(dataset_id: int, payload: ConfirmMappingRequest, db: Session = Depends(get_db)):
    ds = db.query(UploadedDataset).filter(UploadedDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")

    # Update mappings
    db_maps = db.query(DatasetColumnMapping).filter(DatasetColumnMapping.dataset_id == ds.id).all()
    mapped_set = set()
    col_to_target = {}
    for dm in db_maps:
        if dm.source_column in payload.mappings:
            dm.target_field = payload.mappings[dm.source_column]
        if dm.target_field:
            mapped_set.add(dm.target_field)
            col_to_target[dm.source_column] = dm.target_field

    compat = _compute_compatibility(mapped_set)
    ds.compatibility_report = compat
    ds.supported_analyses = compat["supported_analyses"]
    ds.status = "Processed"

    # Ingest up to 100 sample rows into MachineReading for demonstration if machine_id present
    raw_path = Path(settings.DATASETS_DIR) / "raw" / ds.filename
    ingested_rows = 0
    if raw_path.exists():
        ext = ds.file_format.lower()
        if ext == "csv":
            df = pd.read_csv(raw_path).head(100)
        elif ext in ("xlsx", "xls"):
            df = pd.read_excel(raw_path).head(100)
        else:
            df = pd.read_json(raw_path).head(100)

        fac = db.query(Facility).first()
        first_machine = db.query(Machine).first()
        if fac and first_machine:
            for _, row in df.iterrows():
                reading = MachineReading(
                    machine_id=first_machine.id,
                    dataset_id=ds.id,
                    is_synthetic=ds.is_synthetic,
                )
                for src_col, tgt in col_to_target.items():
                    val = row.get(src_col)
                    if pd.notna(val) and hasattr(reading, tgt) and tgt not in ("machine_id", "timestamp", "machine_type", "failure_status"):
                        try:
                            setattr(reading, tgt, float(val))
                        except Exception:
                            pass
                db.add(reading)
                ingested_rows += 1

    db.add(AuditLog(action="DATASET_PROCESSED", resource=ds.filename, details={"ingested_rows": ingested_rows}))
    db.commit()
    return {"status": "Processed", "ingested_rows": ingested_rows, "compatibility_report": compat}


@router.post("/load-sample")
def load_sample_ai4i(db: Session = Depends(get_db)):
    sample_path = Path(settings.DATASETS_DIR) / "sample" / "ai4i_2020_sample.csv"
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="Sample AI4I dataset not found")

    df = pd.read_csv(sample_path)
    ds = UploadedDataset(
        name="AI4I 2020 Predictive Maintenance (Synthetic Demo)",
        filename="ai4i_2020_sample.csv",
        file_format="CSV",
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        quality_score=100.0,
        missing_count=0,
        duplicate_count=0,
        supported_analyses=["AI4I Failure Classification & XAI", "Statistical Anomaly Detection"],
        compatibility_report={"supported_analyses": ["AI4I Failure Classification & XAI", "Statistical Anomaly Detection"], "ai4i_compatible": True, "missing_ai4i_features": []},
        is_synthetic=True,
        status="Processed",
    )
    db.add(ds)
    db.commit()
    return {"dataset_id": ds.id, "filename": ds.filename, "row_count": ds.row_count, "quality_score": 100.0}
