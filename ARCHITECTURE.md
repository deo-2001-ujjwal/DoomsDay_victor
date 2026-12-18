# TITAN AI — System Architecture

## 1. High-Level Architecture
```text
┌──────────────────────────────────────────────────────────────────────┐
│                   Browser (React 18 + TypeScript + Vite)             │
│  Zustand Store • ECharts • React Flow • Tailwind CSS • Lucide Icons  │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ HTTP (/api/*) & WebSocket (/ws/*)
                                ▼
┌──────────────────────────────────────────────────────────────────────┐
│            Nginx Reverse Proxy (Docker) / Vite Proxy (Dev)           │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────────┐
│                 FastAPI Application (backend/app/main.py)            │
│  ┌──────────────┬───────────────┬────────────────┬────────────────┐  │
│  │ Auth & RBAC  │ ML & XAI      │ Operations     │ Knowledge/Sim  │  │
│  │ (JWT/bcrypt) │ (scikit-learn)│ (NetworkX/INR) │ (WS/PDF/XLSX)  │  │
│  └──────┬───────┴───────┬───────┴────────┬───────┴────────┬───────┘  │
└─────────┼───────────────┼────────────────┼────────────────┼──────────┘
          │               │                │                │
          ▼               ▼                ▼                ▼
┌─────────────────┐ ┌───────────┐ ┌────────────────┐ ┌─────────────────┐
│ SQLite (Local)  │ │ joblib    │ │ datasets/      │ │ Optional Ollama │
│ PostgreSQL(Prod)│ │ models    │ │ raw/ & sample/ │ │ (localhost:11434│
└─────────────────┘ └───────────┘ └────────────────┘ └─────────────────┘
```

## 2. Backend Layering (`backend/app/`)
- **`core/`:** `config.py` (Pydantic Settings) and `security.py` (bcrypt hashing, JWT tokens, `get_current_user`, `require_roles`).
- **`database/`:** `session.py` (SQLAlchemy engine with SQLite `PRAGMA foreign_keys=ON` or PostgreSQL `psycopg2`), `base.py`.
- **`models/`:** `all_models.py` defining all 22 ORM tables.
- **`ml/`:**
  - `dataset_generator.py`: Synthetic AI4I 2020 and C-MAPSS demo dataset generators.
  - `trainer.py`: Training & held-out evaluation for Logistic Regression, Random Forest, HistGradientBoosting, Isolation Forest, and C-MAPSS RUL Regressor.
  - `predictor.py`: Physical bounds validation, OOD checks, inference, and dynamic local feature attributions.
  - `anomaly.py`: Rolling Z-score, EWMA drift, and Isolation Forest anomaly detection.
  - `similarity.py`: Standardized cosine-similarity historical incident lookup.
- **`services/`:** `dependency_service.py` (NetworkX), `financial_service.py` (INR risk/savings), `scheduler_service.py` (maintenance priority queue), `document_service.py` (PyMuPDF/OpenPyXL parsing), `copilot_service.py` (TITAN CORE), `seed_service.py` (idempotent startup seeding).
- **`simulation/`:** `engine.py` (`FactorySimulator` with 10 scenarios & reproducible seeds).
- **`reports/`:** `generator.py` (ReportLab PDF & OpenPyXL Excel streams).
- **`api/`:** `auth.py`, `dashboard.py`, `machines.py`, `datasets.py`, `ml_routes.py`, `operations.py`, `knowledge.py`.

## 3. Frontend Layering (`frontend/src/`)
- **`stores/appStore.ts`:** Theme (`stark`/`doom`), auth token/user, facility filter, sidebar state, reduced motion, alert threshold, command palette state.
- **`services/api.ts`:** Axios instance injecting `Bearer` token and `formatINR` currency formatter.
- **`layouts/MainLayout.tsx`:** Collapsible 18-item sidebar, top bar with facility selector, `Ctrl+K`, theme switcher, notifications, and user profile.
- **`pages/`:** 20 route views covering all 18 navigation items plus `LoginPage` and `MachineDetailPage`.
