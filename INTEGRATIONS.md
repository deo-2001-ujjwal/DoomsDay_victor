# TITAN AI — Integrations & Data Sources (`INTEGRATIONS.md`)

| Integration / Library | Purpose | Status in TITAN AI | Location |
| :--- | :--- | :--- | :--- |
| **UCI AI4I 2020 Dataset** | Predictive maintenance classification benchmark | Synthetic demo auto-generated; official downloader script included | `backend/app/ml/dataset_generator.py`, `scripts/download_datasets.py` |
| **NASA C-MAPSS Style** | Run-to-failure replay & RUL regression | Synthetic cycle-level demo auto-generated | `backend/app/ml/dataset_generator.py` |
| **Scikit-Learn & Joblib** | Classification, Isolation Forest, RUL Regression | Active & trained on startup | `backend/app/ml/trainer.py` |
| **NetworkX & React Flow** | Factory dependency topology & failure simulation | Active | `backend/app/services/dependency_service.py`, `DependencyMapPage.tsx` |
| **Apache ECharts** | Interactive trends, distributions, XAI bars, replay charts | Active | `OverviewPage.tsx`, `ExplainableAIPage.tsx`, `HistoricalReplayPage.tsx` |
| **PyMuPDF (`fitz`)** | PDF maintenance report text extraction | Active | `backend/app/services/document_service.py` |
| **OpenPyXL** | Excel `.xlsx` dataset ingestion & report export | Active | `datasets.py`, `document_service.py`, `generator.py` |
| **ReportLab** | Print-friendly PDF report generation | Active | `backend/app/reports/generator.py` |
| **PostgreSQL (`psycopg2`)** | Production database in Docker Compose | Active in `docker-compose.yml` | `backend/app/database/session.py` |
| **Ollama (Local LLM)** | Optional conversational fallback | Optional (`use_ollama=True`) | `backend/app/services/copilot_service.py` |
| **Cloudflare Tunnel** | Remote demo HTTPS exposure for `localhost:5173` | Supported (`allowedHosts: true`) | `frontend/vite.config.ts`, `frontend/nginx.conf` |
