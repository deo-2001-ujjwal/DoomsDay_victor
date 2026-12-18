# TITAN AI — Setup & Deployment Guide (`SETUP.md`)

## Prerequisites
- **Python:** 3.11+ (verified on Python 3.14.7)
- **Node.js:** 20+ and npm (verified on Node v24.20.0, npm 11.19.0)
- **Optional:** Docker & Docker Compose v2+ (`Docker 29.8.0` / `Compose v5.5.1` verified)

---

## Option A: Local Development (SQLite — Zero External Services)

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```
On first startup, the backend creates `backend/titan_ai.db`, generates `datasets/sample/ai4i_2020_sample.csv` and `datasets/sample/cmapss_sample.csv`, trains all 5 ML models into `trained_models/`, and seeds 24 machines.

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Access **http://localhost:5173/**.

### 3. One-Command Windows Startup
```powershell
.\scripts\start_titan.ps1
```

---

## Option B: Docker Compose (PostgreSQL 16 + FastAPI + Nginx)
Ensure Docker Desktop / Docker Engine is running, then from the repository root:
```powershell
docker compose up -d --build
```
- **Frontend (Nginx):** `http://localhost:5173/` (proxies `/api/` and `/ws/` to `backend:8000`)
- **Backend (FastAPI):** `http://localhost:8000/docs`
- **Database (PostgreSQL):** `localhost:5432` (`titan` / `titan_secret` / `titan_ai`)

---

## Option C: Remote Demo via Cloudflare Tunnel
While either local Vite or Docker Nginx is running on port `5173`:
```powershell
winget install Cloudflare.cloudflared
cloudflared tunnel --url http://localhost:5173
```
Share the generated `https://<random>.trycloudflare.com` URL. (`frontend/vite.config.ts` already sets `allowedHosts: true` for Vite dev mode.)

---

## Demo Login Accounts
| Role | Email | Password |
| :--- | :--- | :--- |
| Administrator | `admin@titan-ai.local` | `titan123` |
| Maintenance Engineer | `engineer@titan-ai.local` | `titan123` |
| Plant Manager | `manager@titan-ai.local` | `titan123` |
| Viewer | `viewer@titan-ai.local` | `titan123` |
