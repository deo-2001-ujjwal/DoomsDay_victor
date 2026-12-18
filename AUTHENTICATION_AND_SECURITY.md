# TITAN AI — Authentication & Security (`AUTHENTICATION_AND_SECURITY.md`)

## 1. Password Hashing & Token Management
Implemented in `backend/app/core/security.py`:
- **Password Hashing:** `bcrypt.hashpw` with per-user random salt (`bcrypt.gensalt()`), verified via `bcrypt.checkpw`. Plaintext passwords are never stored.
- **JWT Tokens:** Signed with `HS256` using `settings.SECRET_KEY` (`create_access_token`), defaulting to `ACCESS_TOKEN_EXPIRE_MINUTES=720`.
- **Frontend Token Handling:** Stored in `localStorage` (`titan_token`) and attached automatically via Axios request interceptor in `frontend/src/services/api.ts`.

## 2. Role-Based Access Control (RBAC)
Four roles are defined in `User.role`:
- `Administrator`
- `Maintenance Engineer`
- `Plant Manager`
- `Viewer`

Backend endpoints use `Depends(get_current_user)` for authenticated routes and `Depends(require_roles(...))` for privileged endpoints (such as `/api/auth/audit-logs`).

## 3. Input Validation & ML Safety
- **Physical Bounds Validation (`predictor.py`):** Rejects physically impossible inputs (e.g., negative RPM, negative torque, negative tool wear, out-of-range Kelvin temperatures) with HTTP `400`.
- **File Upload Validation (`datasets.py`, `knowledge.py`):** Restricts dataset uploads to `.csv`, `.xlsx`, `.xls`, `.json` and maintenance documents to `.pdf`, `.txt`, `.xlsx`, `.xls`, `.log`, `.md`.
- **Human-in-the-Loop Control:** Work orders default to `human_approved=False` (`Pending Approval`), and extracted document fields default to `Pending Review`. TITAN AI never directly actuates physical machinery.

## 4. Audit Logging
Security and operational events (`USER_LOGIN`, `SYSTEM_INITIALIZED`, `RUN_ML_PREDICTION`, `DATASET_UPLOADED`, `DATASET_PROCESSED`, `MODEL_ACTIVATED`, `MODELS_RETRAINED`, `WORK_ORDER_CREATED`, `WORK_ORDER_UPDATED`, `ANOMALY_*`) are recorded in the `audit_logs` table with timestamp, resource, and details.
