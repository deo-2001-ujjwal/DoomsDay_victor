# TITAN AI — Database Schema (`DATABASE.md`)

**ORM:** SQLAlchemy 2.x (`backend/app/models/all_models.py`)  
**Local Development:** SQLite (`backend/titan_ai.db`) with `PRAGMA foreign_keys=ON`  
**Production / Docker:** PostgreSQL 16 (`postgresql+psycopg2://titan:titan_secret@db:5432/titan_ai`)

---

## Entity Overview (22 Tables)

| # | Table Name | Model Class | Key Columns & Relationships |
| :---: | :--- | :--- | :--- |
| 1 | `users` | `User` | `id`, `email` (unique), `full_name`, `hashed_password`, `role`, `is_active` |
| 2 | `facilities` | `Facility` | `id`, `code` (unique), `name`, `location`, `description` |
| 3 | `machines` | `Machine` | `id`, `machine_code` (unique), `category`, `machine_type` (L/M/H), `facility_id` -> `facilities.id`, `status`, `health_score`, `failure_risk`, `criticality`, `is_synthetic` |
| 4 | `machine_readings` | `MachineReading` | `id`, `machine_id` -> `machines.id`, `dataset_id` -> `uploaded_datasets.id`, `timestamp`, `air_temperature`, `process_temperature`, `rotational_speed`, `torque`, `tool_wear`, `vibration`, `is_synthetic`; composite index `(machine_id, timestamp)` |
| 5 | `uploaded_datasets` | `UploadedDataset` | `id`, `name`, `filename`, `file_format`, `row_count`, `quality_score`, `supported_analyses` (JSON), `compatibility_report` (JSON), `status` |
| 6 | `dataset_column_mappings` | `DatasetColumnMapping` | `id`, `dataset_id` -> `uploaded_datasets.id`, `source_column`, `target_field`, `detected_dtype`, `confidence` |
| 7 | `machine_health_records` | `MachineHealthRecord` | `id`, `machine_id` -> `machines.id`, `recorded_at`, `health_score`, `status` |
| 8 | `failure_predictions` | `FailurePrediction` | `id`, `machine_id` -> `machines.id`, `model_id` -> `machine_learning_models.id`, `failure_probability`, `predicted_failure`, `probable_category`, `contributing_factors` (JSON), `alert_threshold` |
| 9 | `anomalies` | `Anomaly` | `id`, `machine_id` -> `machines.id`, `severity`, `anomaly_type`, `affected_parameter`, `expected_range`, `observed_value`, `deviation_pct`, `anomaly_score`, `status`, `assigned_to` |
| 10 | `maintenance_records` | `MaintenanceRecord` | `id`, `machine_id` -> `machines.id`, `maintenance_date`, `maintenance_type`, `failure_category`, `symptoms`, `action_taken`, `downtime_hours`, `cost_inr`, `outcome` |
| 11 | `maintenance_documents` | `MaintenanceDocument` | `id`, `filename`, `file_type`, `extracted_fields` (JSON), `extraction_confidence`, `raw_excerpt`, `review_status` |
| 12 | `technicians` | `Technician` | `id`, `name`, `specialty`, `shift`, `availability`, `hourly_rate_inr` |
| 13 | `work_orders` | `WorkOrder` | `id`, `order_code` (unique), `machine_id` -> `machines.id`, `technician_id` -> `technicians.id`, `priority`, `status`, `human_approved`, `approved_by` |
| 14 | `financial_settings` | `FinancialSetting` | `id`, `machine_id` (nullable unique), `currency` (`INR`), `production_loss_per_hour`, `expected_downtime_hours`, `emergency_repair_cost`, `planned_maintenance_cost`, `spare_part_cost`, `labour_cost`, `post_maintenance_risk`, `annual_budget_inr` |
| 15 | `dependency_connections` | `DependencyConnection` | `id`, `source_machine_id` -> `machines.id`, `target_machine_id` -> `machines.id`, `connection_type` (`primary`/`backup`/`parallel`), `capacity_share_pct`, `priority` |
| 16 | `simulation_sessions` | `SimulationSession` | `id`, `session_code` (unique), `scenario`, `seed`, `speed_multiplier`, `status` |
| 17 | `saved_scenarios` | `SavedScenario` | `id`, `name`, `machine_id` -> `machines.id`, `parameters` (JSON), `baseline_risk`, `simulated_risk`, `financial_impact_inr` |
| 18 | `machine_learning_models` | `MachineLearningModel` | `id`, `name`, `version`, `algorithm`, `task_type`, `dataset_name`, `feature_schema` (JSON), `artifact_path`, `is_active`, `is_synthetic_data` |
| 19 | `model_evaluation_metrics` | `ModelEvaluationMetric` | `id`, `model_id` -> `machine_learning_models.id`, `precision`, `recall`, `f1_score`, `roc_auc`, `pr_auc`, `false_positive_rate`, `brier_score`, `mae`, `rmse`, `confusion_matrix` (JSON) |
| 20 | `notifications` | `Notification` | `id`, `title`, `message`, `severity`, `is_read`, `link` |
| 21 | `technician_feedback` | `TechnicianFeedback` | `id`, `anomaly_id` -> `anomalies.id`, `prediction_id` -> `failure_predictions.id`, `is_accurate`, `notes`, `submitted_by` |
| 22 | `audit_logs` | `AuditLog` | `id`, `user_email`, `action`, `resource`, `details` (JSON), `created_at` |
