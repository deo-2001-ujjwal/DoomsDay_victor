# TITAN AI — Predictive Maintenance Intelligence System

> **"Predict the Unseen. Prevent the Unexpected."**

TITAN AI is a production-oriented, software-only AI predictive maintenance and industrial intelligence platform. It combines real machine learning models, anomaly detection, explainable AI, interactive What-If simulation, factory dependency topology analysis, INR financial risk modeling, historical run-to-failure replay, and automated PDF/Excel reporting — all running locally with zero paid API or physical sensor dependencies.

---

## Key Features Implemented

### 1. Dual Visual Themes (STARK MODE | DOOM MODE)
- **STARK MODE:** Deep crimson metallic accents (`#E1062C`), energy red (`#FF304F`), reactor cyan (`#51E5FF`), metallic gold (`#D4A853`), circular arc-reactor core.
- **DOOM MODE:** Emerald power (`#00C878`), mystic green (`#9AFFCE`), metallic silver (`#AAB7B3`), hexagonal energy core.
- Semantic machine health indicators (`Healthy`, `Warning`, `Critical`, `Offline`, `Under Maintenance`) remain consistent across both themes.

### 2. Command Center & 18 Functional Modules
1. **01. Overview:** Central Intelligence Core, KPI row, ECharts 7-day fleet health trend, risk distribution, Top 5 high-risk machines, interactive fleet heatmap, anomalies, work orders, and activity log.
2. **02. Machine Explorer:** Grid & Table views, status/category/search filters, and detailed machine pages with custom equipment SVGs, telemetry charts, live ML prediction trigger, and PDF export.
3. **03. Live Simulation:** Reproducible Python WebSocket telemetry streaming across 24 virtual machines with 10 industrial scenarios and manual anomaly injection (`SIMULATION MODE` clearly labelled).
4. **04. Factory Dependency Map:** Interactive React Flow + NetworkX topology with failure simulation, blocked vs. backup-rerouted paths, capacity reduction %, 8h downtime loss (INR), and single-point-of-failure detection.
5. **05. Failure Prediction:** Leakage-free scikit-learn pipelines (Logistic Regression, Random Forest, HistGradientBoosting) with configurable alert threshold and physical bounds validation.
6. **06. Anomaly Detection:** Isolation Forest + Rolling Z-Score + EWMA drift detection with Acknowledge / Assign / Resolve / Technician Feedback workflow.
7. **07. Explainable AI (XAI):** Dynamic local feature attributions and global feature importance charts (explicitly labelled as model explanations, not confirmed physical root causes).
8. **08. What-If Laboratory:** Split-screen Dual-Energy-Core simulator recalculating predictions in real time from the trained ML model, with out-of-distribution (OOD) warnings and saved scenario comparison.
9. **09. Historical Failure Replay & RUL:** Run-to-failure replay on C-MAPSS-style synthetic data with separate Random Forest RUL regressor (strictly in cycles, asset-level train/test split).
10. **10. Maintenance Planner:** Priority ranking combining risk, criticality, downstream dependencies, and safety LOTO notes.
11. **11. Financial Intelligence:** INR-first Breakdown Cost, Expected Breakdown Loss, Expected Net Savings, Best/Worst-case bounds, and budget utilization.
12. **12. Work Orders:** Human-in-the-loop approval workflow and technician roster.
13. **13. Data Center:** Drag-and-drop CSV/XLSX/JSON upload, schema mapping editor, quality score, and ML compatibility report.
14. **14. Maintenance Documents:** PDF/TXT/Excel extraction (PyMuPDF & OpenPyXL) with extraction confidence and human review.
15. **15. AI Copilot (TITAN CORE):** Deterministic database-grounded assistant (plus optional local Ollama fallback).
16. **16. Reports:** Downloadable PDF (ReportLab) and Excel (OpenPyXL) reports.
17. **17. Settings:** Theme, reduced-motion accessibility, alert threshold, and RBAC audit logs.
18. **18. Model Performance:** Held-out Precision, Recall, F1, ROC-AUC, PR-AUC, FPR, Brier Score, Confusion Matrix, model activation, and retraining.

---

## Local Installation & Startup

### Prerequisites
- Python 3.11+ (tested on Python 3.14.7)
- Node.js 20+ and npm

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```
On first startup, the backend automatically initializes SQLite (`backend/titan_ai.db`), generates sample datasets in `datasets/sample/`, trains all 5 ML models into `trained_models/`, and seeds 24 machines.

### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in your browser.

### One-Command Startup (Windows)
```powershell
.\scripts\start_titan.ps1
```

### Docker Compose (Production with PostgreSQL)
```bash
docker compose up --build
```

---

## Demo Login Credentials
The login page includes one-click demo buttons for all 4 roles:
- **Administrator:** `admin@titan-ai.local` / `titan123`
- **Maintenance Engineer:** `engineer@titan-ai.local` / `titan123`
- **Plant Manager:** `manager@titan-ai.local` / `titan123`
- **Viewer:** `viewer@titan-ai.local` / `titan123`

---

## 5-Minute Hackathon Demonstration Guide
1. **0:00 – 0:45 (Command Center & Dual Theme):** Log in as Admin, show the Fleet Health Intelligence Core, KPIs, and toggle **STARK MODE | DOOM MODE** in the top bar.
2. **0:45 – 1:45 (Machine Detail & XAI):** Click `M-102` in Top 5 High-Risk Machines, click **Run ML Prediction** (scanning effect), inspect local model attributions and similar historical incidents.
3. **1:45 – 2:45 (What-If Laboratory):** Click **Open in What-If Lab**, drag Torque and Tool Wear sliders down to watch the simulated core and INR exposure drop in real time.
4. **2:45 – 3:45 (Factory Dependency Map & Financial):** Open **Factory Dependency Map**, click `M-102` to simulate failure and show capacity reduction, backup rerouting via `M-109`, and 8h downtime loss in INR.
5. **3:45 – 4:30 (Historical Replay & Live Simulation):** Show **Historical Failure Replay** (10x playback + RUL cycles) and **Live Simulation** WebSocket streaming with **Inject Torque Spike**.
6. **4:30 – 5:00 (TITAN CORE Copilot & Reports):** Ask TITAN CORE *"Which machine should receive maintenance first?"* and download a PDF report from **Reports**.

---

## Implemented vs. Optional/External Features
- **Implemented & Active Locally:** All 18 UI modules, SQLite/PostgreSQL 22-table schema, scikit-learn ML training/inference (Logistic Regression, Random Forest, HistGradientBoosting, Isolation Forest, RUL Regressor), NetworkX dependency simulation, ReportLab PDF & OpenPyXL Excel exports, PyMuPDF document extraction, WebSocket simulation.
- **Optional External Integrations:**
  - **Official UCI AI4I 2020 Dataset:** Download anytime using `python scripts/download_datasets.py` (by default, a clearly labelled synthetic demonstration dataset is used so the app works 100% offline).
  - **Local LLM (Ollama):** Optional enhancement in `copilot_service.py` if Ollama is running on `http://localhost:11434`; deterministic DB-grounded Q&A works out-of-the-box without Ollama.
  - **XGBoost / SHAP / OR-Tools:** Optional packages in `requirements.txt` (commented for Python 3.14 wheel compatibility); scikit-learn `HistGradientBoostingClassifier`, perturbation-based exact local attribution, and transparent priority scheduling are active by default.
