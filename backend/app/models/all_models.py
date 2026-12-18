from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    JSON,
    Index,
)
from sqlalchemy.orm import relationship
from app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="Viewer")  # Administrator, Maintenance Engineer, Plant Manager, Viewer
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    machines = relationship("Machine", back_populates="facility", cascade="all, delete-orphan")


class Machine(Base):
    __tablename__ = "machines"

    id = Column(Integer, primary_key=True, index=True)
    machine_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False, index=True)  # CNC, Motor, Pump, Compressor, Conveyor, Inspection, Packaging
    machine_type = Column(String(20), nullable=False, default="M")  # L, M, H (AI4I compatible)
    facility_id = Column(Integer, ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="Healthy", index=True)  # Healthy, Warning, Critical, Offline, Insufficient Data, Under Maintenance
    health_score = Column(Float, nullable=False, default=95.0)
    failure_risk = Column(Float, nullable=False, default=0.05)
    criticality = Column(String(30), nullable=False, default="Medium")  # Low, Medium, High, Critical
    capacity_units_per_hr = Column(Float, nullable=False, default=100.0)
    hourly_revenue_inr = Column(Float, nullable=False, default=25000.0)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    last_maintenance_date = Column(DateTime(timezone=True), nullable=True)
    latest_data_timestamp = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    facility = relationship("Facility", back_populates="machines")
    readings = relationship("MachineReading", back_populates="machine", cascade="all, delete-orphan")
    predictions = relationship("FailurePrediction", back_populates="machine", cascade="all, delete-orphan")
    anomalies = relationship("Anomaly", back_populates="machine", cascade="all, delete-orphan")


class MachineReading(Base):
    __tablename__ = "machine_readings"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id = Column(Integer, ForeignKey("uploaded_datasets.id", ondelete="SET NULL"), nullable=True, index=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    cycle = Column(Integer, nullable=True)
    air_temperature = Column(Float, nullable=True)
    process_temperature = Column(Float, nullable=True)
    rotational_speed = Column(Float, nullable=True)
    torque = Column(Float, nullable=True)
    tool_wear = Column(Float, nullable=True)
    operating_hours = Column(Float, nullable=True)
    production_load = Column(Float, nullable=True)
    energy_consumption = Column(Float, nullable=True)
    vibration = Column(Float, nullable=True)
    extra_sensors = Column(JSON, nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)

    machine = relationship("Machine", back_populates="readings")

    __table_args__ = (
        Index("ix_readings_machine_ts", "machine_id", "timestamp"),
    )


class UploadedDataset(Base):
    __tablename__ = "uploaded_datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    file_format = Column(String(20), nullable=False)
    row_count = Column(Integer, nullable=False, default=0)
    column_count = Column(Integer, nullable=False, default=0)
    quality_score = Column(Float, nullable=False, default=0.0)
    missing_count = Column(Integer, nullable=False, default=0)
    duplicate_count = Column(Integer, nullable=False, default=0)
    supported_analyses = Column(JSON, nullable=False, default=list)
    compatibility_report = Column(JSON, nullable=False, default=dict)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    status = Column(String(50), nullable=False, default="Uploaded")  # Uploaded, Mapped, Processed
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    mappings = relationship("DatasetColumnMapping", back_populates="dataset", cascade="all, delete-orphan")


class DatasetColumnMapping(Base):
    __tablename__ = "dataset_column_mappings"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("uploaded_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    source_column = Column(String(255), nullable=False)
    target_field = Column(String(100), nullable=True)
    detected_dtype = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False, default=1.0)

    dataset = relationship("UploadedDataset", back_populates="mappings")


class MachineHealthRecord(Base):
    __tablename__ = "machine_health_records"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    health_score = Column(Float, nullable=False)
    status = Column(String(50), nullable=False)
    is_synthetic = Column(Boolean, default=False, nullable=False)


class FailurePrediction(Base):
    __tablename__ = "failure_predictions"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    model_id = Column(Integer, ForeignKey("machine_learning_models.id", ondelete="SET NULL"), nullable=True)
    predicted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    failure_probability = Column(Float, nullable=False)
    predicted_failure = Column(Boolean, nullable=False)
    probable_category = Column(String(100), nullable=True)
    contributing_factors = Column(JSON, nullable=False, default=list)
    input_snapshot = Column(JSON, nullable=False, default=dict)
    alert_threshold = Column(Float, nullable=False, default=0.5)
    is_synthetic = Column(Boolean, default=False, nullable=False)

    machine = relationship("Machine", back_populates="predictions")


class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    detected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    severity = Column(String(30), nullable=False, index=True)  # Low, Medium, High, Critical
    anomaly_type = Column(String(100), nullable=False)
    affected_parameter = Column(String(100), nullable=False)
    expected_range = Column(String(100), nullable=False)
    observed_value = Column(Float, nullable=False)
    deviation_pct = Column(Float, nullable=False)
    anomaly_score = Column(Float, nullable=False)
    status = Column(String(40), nullable=False, default="Open", index=True)  # Open, Acknowledged, Assigned, Resolved
    assigned_to = Column(String(255), nullable=True)
    recommended_action = Column(Text, nullable=False)
    is_synthetic = Column(Boolean, default=False, nullable=False)

    machine = relationship("Machine", back_populates="anomalies")


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    maintenance_date = Column(DateTime(timezone=True), nullable=False, index=True)
    maintenance_type = Column(String(50), nullable=False)  # Preventive, Corrective, Emergency, Inspection
    failure_category = Column(String(100), nullable=True)
    symptoms = Column(Text, nullable=True)
    action_taken = Column(Text, nullable=False)
    downtime_hours = Column(Float, nullable=False, default=0.0)
    cost_inr = Column(Float, nullable=False, default=0.0)
    outcome = Column(String(100), nullable=False, default="Resolved")
    technician_name = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class MaintenanceDocument(Base):
    __tablename__ = "maintenance_documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(30), nullable=False)
    extracted_fields = Column(JSON, nullable=False, default=dict)
    extraction_confidence = Column(Float, nullable=False, default=0.0)
    raw_excerpt = Column(Text, nullable=True)
    review_status = Column(String(40), nullable=False, default="Pending Review")  # Pending Review, Approved, Rejected
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Technician(Base):
    __tablename__ = "technicians"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    specialty = Column(String(100), nullable=False)
    shift = Column(String(50), nullable=False, default="Day")
    availability = Column(String(50), nullable=False, default="Available")
    hourly_rate_inr = Column(Float, nullable=False, default=1200.0)


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_code = Column(String(50), unique=True, nullable=False, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    technician_id = Column(Integer, ForeignKey("technicians.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(String(30), nullable=False, default="Medium")  # Low, Medium, High, Critical
    status = Column(String(40), nullable=False, default="Pending Approval")  # Pending Approval, Approved, Scheduled, In Progress, Completed
    scheduled_date = Column(DateTime(timezone=True), nullable=True)
    estimated_hours = Column(Float, nullable=False, default=4.0)
    estimated_cost_inr = Column(Float, nullable=False, default=15000.0)
    spare_parts_required = Column(String(255), nullable=True)
    human_approved = Column(Boolean, default=False, nullable=False)
    approved_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class FinancialSetting(Base):
    __tablename__ = "financial_settings"

    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=True, unique=True)
    currency = Column(String(10), nullable=False, default="INR")
    production_loss_per_hour = Column(Float, nullable=False, default=45000.0)
    expected_downtime_hours = Column(Float, nullable=False, default=8.0)
    emergency_repair_cost = Column(Float, nullable=False, default=120000.0)
    planned_maintenance_cost = Column(Float, nullable=False, default=28000.0)
    spare_part_cost = Column(Float, nullable=False, default=18000.0)
    labour_cost = Column(Float, nullable=False, default=10000.0)
    post_maintenance_risk = Column(Float, nullable=False, default=0.05)
    annual_budget_inr = Column(Float, nullable=False, default=5000000.0)
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DependencyConnection(Base):
    __tablename__ = "dependency_connections"

    id = Column(Integer, primary_key=True, index=True)
    source_machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    target_machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False, index=True)
    connection_type = Column(String(40), nullable=False, default="primary")  # primary, backup, parallel
    capacity_share_pct = Column(Float, nullable=False, default=100.0)
    priority = Column(Integer, nullable=False, default=1)
    layout_name = Column(String(100), nullable=False, default="Default Factory Line")


class SimulationSession(Base):
    __tablename__ = "simulation_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_code = Column(String(64), unique=True, nullable=False)
    scenario = Column(String(100), nullable=False)
    seed = Column(Integer, nullable=False, default=42)
    speed_multiplier = Column(Float, nullable=False, default=1.0)
    status = Column(String(30), nullable=False, default="Idle")  # Running, Paused, Stopped
    started_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    ended_at = Column(DateTime(timezone=True), nullable=True)


class SavedScenario(Base):
    __tablename__ = "saved_scenarios"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    machine_id = Column(Integer, ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    parameters = Column(JSON, nullable=False)
    baseline_risk = Column(Float, nullable=False)
    simulated_risk = Column(Float, nullable=False)
    financial_impact_inr = Column(Float, nullable=False, default=0.0)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class MachineLearningModel(Base):
    __tablename__ = "machine_learning_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    version = Column(String(50), nullable=False)
    algorithm = Column(String(100), nullable=False)
    task_type = Column(String(50), nullable=False)  # failure_classification, anomaly_detection, rul_regression
    dataset_name = Column(String(150), nullable=False)
    feature_schema = Column(JSON, nullable=False, default=list)
    artifact_path = Column(String(500), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_synthetic_data = Column(Boolean, default=False, nullable=False)
    trained_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    metrics = relationship("ModelEvaluationMetric", back_populates="model", cascade="all, delete-orphan")


class ModelEvaluationMetric(Base):
    __tablename__ = "model_evaluation_metrics"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, ForeignKey("machine_learning_models.id", ondelete="CASCADE"), nullable=False, index=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    roc_auc = Column(Float, nullable=True)
    pr_auc = Column(Float, nullable=True)
    false_positive_rate = Column(Float, nullable=True)
    brier_score = Column(Float, nullable=True)
    mae = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    confusion_matrix = Column(JSON, nullable=True)
    extra_metrics = Column(JSON, nullable=True)

    model = relationship("MachineLearningModel", back_populates="metrics")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(30), nullable=False, default="Info")  # Info, Warning, Critical
    is_read = Column(Boolean, default=False, nullable=False)
    link = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class TechnicianFeedback(Base):
    __tablename__ = "technician_feedback"

    id = Column(Integer, primary_key=True, index=True)
    anomaly_id = Column(Integer, ForeignKey("anomalies.id", ondelete="CASCADE"), nullable=True)
    prediction_id = Column(Integer, ForeignKey("failure_predictions.id", ondelete="CASCADE"), nullable=True)
    is_accurate = Column(Boolean, nullable=False)
    notes = Column(Text, nullable=True)
    submitted_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String(255), nullable=True)
    action = Column(String(150), nullable=False, index=True)
    resource = Column(String(150), nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
