# TITAN AI — Feature Development Guide (`FEATURE_DEVELOPMENT.md`)

## 1. Adding a New Backend API Endpoint
1. Add or update the SQLAlchemy model in `backend/app/models/all_models.py`.
2. Implement business logic in `backend/app/services/` or `backend/app/ml/`.
3. Expose the route in the appropriate router under `backend/app/api/` (e.g., `ml_routes.py`, `operations.py`, `knowledge.py`) using Pydantic request models.
4. Enforce role permissions via `Depends(require_roles("Administrator", "Maintenance Engineer"))` where mutating sensitive state.
5. Add an integration test in `backend/tests/test_api_and_ml.py` and run `pytest`.

## 2. Adding a New ML Model
1. Place training logic in `backend/app/ml/trainer.py`.
2. **Mandatory Guardrails:**
   - Remove all target leakage columns (`UDI`, `Product ID`, `Machine failure`, `TWF`, `HDF`, `PWF`, `OSF`, `RNF`).
   - Fit scalers/encoders strictly on `X_train`.
   - For run-to-failure data (C-MAPSS), split by `unit_id` using `GroupShuffleSplit` so no asset spans train and test.
   - Save the serialized bundle to `trained_models/` with `feature_schema` and `feature_stats`.
3. Register the model and its held-out metrics in `MachineLearningModel` and `ModelEvaluationMetric`.

## 3. Adding a New Frontend Page
1. Create `<Feature>Page.tsx` in `frontend/src/pages/`.
2. Use CSS variables (`var(--bg-panel)`, `var(--border-subtle)`, `var(--accent-secondary)`, `var(--text-muted)`) and `.titan-panel` so the page automatically adapts to **STARK MODE** and **DOOM MODE**.
3. Use `StatusBadge` for all machine/alert statuses so semantic colors stay consistent across themes.
4. Register the route in `frontend/src/App.tsx`, add it to `NAV_GROUPS` in `frontend/src/layouts/MainLayout.tsx`, and add it to `ROUTES` in `frontend/src/components/CommandPalette.tsx`.
5. Verify with `npm run build` (`tsc && vite build`).
