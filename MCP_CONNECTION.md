# TITAN AI — MCP & External Tool Connection Guide (`MCP_CONNECTION.md`)

## 1. Current State
TITAN AI operates **100% locally** without requiring external MCP servers or paid cloud AI APIs. All predictive, anomaly, financial, dependency, and copilot workflows are backed by FastAPI REST/WebSocket endpoints and SQLAlchemy.

## 2. Connecting TITAN AI to an MCP Server (Extensible Pattern)
If you wish to expose TITAN AI's telemetry, predictions, and work orders as **Model Context Protocol (MCP)** tools to external AI agents or IDEs:

1. **FastAPI OpenAPI → MCP Bridge:**
   FastAPI automatically serves its full OpenAPI 3.1 schema at `/openapi.json` and Swagger UI at `/docs`. Any MCP-OpenAPI bridge can wrap `/api/machines`, `/api/ml/predict`, `/api/ops/anomalies`, `/api/ops/financial/overview`, and `/api/knowledge/copilot`.
2. **Recommended Read-Only vs. Mutating Tool Split:**
   - **Read-Only MCP Tools:** `get_dashboard_overview`, `list_machines`, `get_machine_detail`, `get_xai_explanation`, `query_titan_core`.
   - **Human-Approved Mutating Tools:** `create_work_order` (always sets `human_approved=False`), `run_anomaly_scan`.
3. **Optional Local LLM Integration (Ollama):**
   `backend/app/services/copilot_service.py` supports forwarding unmatched natural-language queries to a local Ollama instance configured via `OLLAMA_BASE_URL` (`http://localhost:11434`) and `OLLAMA_MODEL` (`llama3.2`) in `.env`.
