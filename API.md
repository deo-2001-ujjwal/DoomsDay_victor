# TITAN AI — REST & WebSocket API Reference (`API.md`)

Base URL (local): `http://127.0.0.1:8000` | Interactive Swagger Docs: `/docs`

---

## 1. Health & Authentication (`/api/auth`)
- `GET /api/health` — Returns `{status, app, version}`.
- `POST /api/auth/login` — Body: `{email, password}`. Returns `{access_token, token_type, user}`.
- `GET /api/auth/me` — Requires `Bearer` token. Returns current user profile.
- `GET /api/auth/demo-accounts` — Lists the 4 local demo accounts.
- `GET /api/auth/audit-logs?limit=50` — Requires `Administrator` or `Plant Manager` role.

## 2. Command Center (`/api/dashboard`)
- `GET /api/dashboard/facilities` — Lists facilities.
- `GET /api/dashboard/overview?facility_id={id}` — Returns KPIs, Intelligence Core metrics, system status, 7D health trend, risk distribution, top 5 risk machines, heatmap, recent anomalies, upcoming work orders, and activity log.
- `GET /api/dashboard/notifications` — Lists notifications.
- `POST /api/dashboard/notifications/{notif_id}/read` — Marks notification as read.

## 3. Machine Explorer (`/api/machines`)
- `GET /api/machines` — Query params: `status`, `category`, `facility_id`, `min_risk`, `max_risk`, `search`.
- `GET /api/machines/{machine_code}` — Returns machine metadata, readings, latest prediction, anomalies, maintenance history, similar historical incidents, and financial impact.
- `POST /api/machines/{machine_code}/predict?threshold=0.5` — Runs active ML classifier on latest telemetry and persists a `FailurePrediction`.

## 4. Data Center (`/api/datasets`)
- `GET /api/datasets` — Lists uploaded/registered datasets.
- `POST /api/datasets/upload` — Multipart file upload (`.csv`, `.xlsx`, `.xls`, `.json`). Returns preview, quality score, suggested column mappings, and compatibility report.
- `POST /api/datasets/{dataset_id}/confirm` — Body: `{mappings}`. Updates mappings and ingests rows into `machine_readings`.
- `POST /api/datasets/load-sample` — Registers `ai4i_2020_sample.csv`.

## 5. AI & Machine Learning (`/api/ml`)
- `POST /api/ml/predict` — Ad-hoc failure prediction with physical bounds validation.
- `GET /api/ml/predictions?limit=30` — Lists recent predictions.
- `POST /api/ml/what-if?machine_id={id}` — Live What-If recalculation + INR financial estimate + OOD warnings.
- `GET /api/ml/scenarios` / `POST /api/ml/scenarios` / `DELETE /api/ml/scenarios/{id}` — Manage saved What-If scenarios.
- `GET /api/ml/xai/{machine_code}` — Local feature attributions & global feature importance.
- `GET /api/ml/replay/units` — Lists C-MAPSS run-to-failure units.
- `GET /api/ml/replay/unit/{unit_id}` — Cycle-by-cycle telemetry, predicted RUL, and replay summary.
- `GET /api/ml/models` — Lists trained models and held-out evaluation metrics.
- `POST /api/ml/models/{model_id}/activate` — Switches active classification model.
- `POST /api/ml/retrain` — Retrains AI4I classifiers and Isolation Forest.

## 6. Operations & Planning (`/api/ops`)
- `GET /api/ops/anomalies` — Filter by `status`, `severity`.
- `POST /api/ops/anomalies/{anomaly_id}/action` — `acknowledge`, `assign`, `resolve` + optional technician feedback.
- `POST /api/ops/anomalies/scan` — Runs Z-score, EWMA, and Isolation Forest scan across active machines.
- `GET /api/ops/dependencies` — Returns nodes and dependency edges.
- `POST /api/ops/dependencies` / `DELETE /api/ops/dependencies/{conn_id}` — Manage dependency links.
- `POST /api/ops/dependencies/simulate-failure/{machine_id}?downtime_hours=8` — NetworkX downstream impact, blocked/rerouted nodes, SPOFs, capacity reduction %, and INR loss.
- `GET /api/ops/financial/overview` — Fleet INR exposure, planned spend, net savings, delay cost, budget utilization.
- `POST /api/ops/financial/calculate` — Custom INR scenario calculator.
- `GET /api/ops/maintenance/priority-queue` — Priority-ranked maintenance queue.
- `GET /api/ops/work-orders` / `POST /api/ops/work-orders` / `POST /api/ops/work-orders/{wo_id}/status` — Work order lifecycle & human approval.
- `GET /api/ops/technicians` — Technician roster.

## 7. Copilot, Documents, Reports & Live Simulation (`/api/knowledge` & `/ws`)
- `POST /api/knowledge/copilot` — Body: `{query, use_ollama}`. Queries TITAN CORE.
- `GET /api/knowledge/documents` / `POST /api/knowledge/documents/upload` / `POST /api/knowledge/documents/{doc_id}/review` — Document extraction & human review.
- `GET /api/knowledge/reports/download?report_type=...&format=pdf|xlsx&machine_code=...` — Streams PDF or Excel file.
- `GET /api/knowledge/simulation/state` / `POST /api/knowledge/simulation/control` — Control simulation (`start`, `pause`, `reset`, `configure`, `inject_anomaly`).
- `WS /ws/simulation` — Streams real-time synthetic telemetry frames.
