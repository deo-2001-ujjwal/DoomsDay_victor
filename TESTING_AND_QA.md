# TITAN AI — Testing & Quality Assurance (`TESTING_AND_QA.md`)

## 1. Automated Backend Integration Tests
**File:** `backend/tests/test_api_and_ml.py`  
**Command:**
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v tests/test_api_and_ml.py
```

### Verified Test Cases (7/7 Passing)
1. `test_health`: Verifies `/api/health` returns `200` and `status: ok`.
2. `test_auth_login_and_me`: Verifies bcrypt login for `admin@titan-ai.local` and JWT `/api/auth/me` role verification.
3. `test_dashboard_and_machines`: Verifies 24 seeded machines in `/api/dashboard/overview`, `/api/machines`, and `/api/machines/M-102`.
4. `test_ml_prediction_and_physical_bounds`: Verifies `/api/ml/predict` probability + feature contributions, and confirms HTTP `400` rejection for negative RPM (`-500`).
5. `test_what_if_and_xai`: Verifies `/api/ml/what-if` simulated health index and `/api/ml/xai/M-102` local attributions.
6. `test_dependency_financial_replay_and_copilot`: Verifies NetworkX failure simulation, INR financial overview, C-MAPSS cycle replay, and TITAN CORE copilot query.
7. `test_reports_download`: Verifies binary PDF (`application/pdf`) and Excel (`.xlsx`) report streaming.

## 2. Frontend TypeScript & Production Build Verification
**Command:**
```powershell
cd frontend
npm run build
```
- Runs `tsc && vite build`.
- Verified exit code `0` with `dist/` bundle generated cleanly.

## 3. Manual QA Checklist
- [x] Theme switching between **STARK MODE** and **DOOM MODE** preserves route/state and semantic status colors.
- [x] `Ctrl+K` command palette navigates across all 18 routes and `M-XXX` machine pages.
- [x] What-If Laboratory sliders update ML probability and INR exposure in real time and flag out-of-distribution inputs.
- [x] Docker Compose stack (`db`, `backend`, `frontend`) builds and passes `/api/health` via Nginx on port `5173`.
