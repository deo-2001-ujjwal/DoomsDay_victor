# TITAN AI — Intelligent Agents & Copilot Architecture (`AGENTS.md`)

## 1. TITAN CORE (Conversational Maintenance Copilot)
Implemented in `backend/app/services/copilot_service.py` (`answer_copilot_query`) and surfaced in `frontend/src/pages/CopilotPage.tsx`.

### Design Principles
- **Zero Hallucination:** All machine readings, failure probabilities, anomaly counts, and INR financial exposures are queried directly from SQLAlchemy models (`Machine`, `MachineReading`, `Anomaly`, `FailurePrediction`, `MaintenanceRecord`, `FinancialSetting`, `DependencyConnection`, `Technician`).
- **Offline-First Deterministic Engine:** Common operational queries work 100% locally without any external LLM:
  - Fleet risk ranking (*"Which machines are currently at risk?"*)
  - Machine-specific diagnostics & XAI attributions (*"Why is machine M-102 critical?"*)
  - Side-by-side machine comparison (*"Compare machine M-101 and M-104"*)
  - Maintenance priority recommendations (*"Which machine should receive maintenance first?"*)
  - Financial exposure in INR (*"What is our estimated financial exposure?"*)
  - Anomaly & weekly summary reports
  - Maintenance document keyword retrieval with source citations
- **Optional Local LLM (Ollama):** When `use_ollama=True` and a local Ollama server is reachable at `OLLAMA_BASE_URL` (`http://localhost:11434`), unmatched open-ended questions can fall back to `OLLAMA_MODEL` (`llama3.2`).

## 2. Automated Analytical Engines (Autonomous Pipelines)
| Engine | Module | Responsibility |
| :--- | :--- | :--- |
| **Failure Predictor** | `backend/app/ml/predictor.py` | Validates physical bounds, detects OOD inputs, predicts failure probability, infers probable failure mode, computes local feature attributions. |
| **Anomaly Scanner** | `backend/app/ml/anomaly.py` | Runs rolling Z-score, EWMA drift, and Isolation Forest checks while deduplicating unresolved alerts. |
| **Similarity Engine** | `backend/app/ml/similarity.py` | Ranks historical maintenance incidents by standardized cosine similarity without leaking future outcomes into features. |
| **Priority Scheduler** | `backend/app/services/scheduler_service.py` | Scores assets by risk, criticality, and downstream dependencies; attaches mandatory LOTO safety notes and requires human approval. |
| **Factory Simulator** | `backend/app/simulation/engine.py` | Streams reproducible synthetic telemetry over WebSockets across 10 selectable industrial scenarios. |
