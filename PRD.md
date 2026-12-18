# TITAN AI — Product Requirements Document (PRD)

**Product Name:** TITAN AI — Predictive Maintenance Intelligence System  
**Tagline:** *"Predict the Unseen. Prevent the Unexpected."*  
**Version:** 1.0.0  

---

## 1. Executive Summary
Industrial equipment often exhibits subtle thermal, torque, speed, and wear anomalies before catastrophic failure. Unexpected downtime causes severe production losses and emergency repair expenses. **TITAN AI** is a 100% software-only predictive maintenance and industrial intelligence platform that ingests historical CSV/XLSX/JSON telemetry, maintenance documents, and software-generated simulations to predict failures, detect anomalies, explain risk drivers, model operational dependencies, and quantify financial exposure in INR.

## 2. Core Constraints
- **Software-Only:** Zero physical hardware, IoT sensor, Arduino, or ESP32 dependencies.
- **Offline-Capable:** All core ML, anomaly detection, XAI, simulation, and reporting run locally without paid API keys.
- **Truthfulness & Governance:**
  - Never fabricate missing input features.
  - Never present synthetic simulation data as real industrial telemetry.
  - Never present model feature attributions as confirmed physical root causes.
  - Require human approval on all maintenance work orders and extracted document records.

## 3. Target Personas & Roles
| Role | Access Scope |
| :--- | :--- |
| **Administrator** | Full system access, model retraining/activation, audit logs, user & system settings |
| **Maintenance Engineer** | Machine diagnostics, anomaly triage, XAI, What-If Lab, work order creation |
| **Plant Manager** | Fleet KPIs, Financial Intelligence (INR), Dependency Map, PDF/Excel reports |
| **Viewer** | Read-only access to dashboards, machine explorer, and analytics |

## 4. Functional Scope (18 Modules)
1. **Command Center (`/`):** Fleet Health Intelligence Core, KPIs, 7D trend, risk distribution, Top 5 high-risk assets, health heatmap.
2. **Machine Explorer (`/machines`, `/machines/:code`):** Grid/Table inventory, filters, custom equipment SVGs, telemetry history, live prediction, similar historical incidents.
3. **Live Simulation (`/live-simulation`):** Reproducible Python WebSocket telemetry across 24 machines and 10 scenarios.
4. **Factory Dependency Map (`/dependencies`):** React Flow + NetworkX topology with failure impact & backup-route simulation.
5. **Failure Prediction (`/predictions`):** Leakage-free ML inference with configurable alert threshold.
6. **Anomaly Detection (`/anomalies`):** Isolation Forest + Rolling Z-score + EWMA drift detection with triage actions.
7. **Explainable AI (`/xai`):** Local feature attributions and global feature importance.
8. **What-If Laboratory (`/what-if`):** Split-screen dual-core simulator recalculating ML risk & INR exposure in real time.
9. **Historical Failure Replay (`/replay`):** Cycle-by-cycle run-to-failure playback with RUL regression.
10. **Maintenance Planner (`/maintenance`):** Risk/criticality/dependency priority ranking with LOTO safety notes.
11. **Financial Intelligence (`/financial`):** INR Breakdown Cost, Expected Breakdown Loss, Net Savings, Best/Worst-case calculator.
12. **Work Orders (`/work-orders`):** Human-approved maintenance execution queue & technician roster.
13. **Data Center (`/data-center`):** Drag-and-drop CSV/XLSX/JSON upload, schema mapping, quality score, compatibility report.
14. **Maintenance Documents (`/documents`):** PDF/TXT/Excel extraction with confidence & human review.
15. **AI Copilot (`/copilot`):** Deterministic database-grounded **TITAN CORE** assistant.
16. **Reports (`/reports`):** Downloadable ReportLab PDF and OpenPyXL Excel exports.
17. **Settings (`/settings`):** Theme, reduced-motion, threshold, and audit logs.
18. **Model Performance (`/model-performance`):** Held-out Precision, Recall, F1, ROC-AUC, PR-AUC, FPR, Brier Score, Confusion Matrix, RUL MAE/RMSE.
