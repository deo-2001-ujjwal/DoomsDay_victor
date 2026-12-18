# TITAN AI — Debugging & Troubleshooting (`DEBUGGING.md`)

## 1. `ModuleNotFoundError: No module named 'psycopg'` in Docker
- **Cause:** SQLAlchemy 2.x defaults `postgresql://` URLs to `psycopg` (v3), while `requirements.txt` installs `psycopg2-binary`.
- **Fix:** Use `postgresql+psycopg2://...` in `DATABASE_URL` (already configured in `docker-compose.yml`).

## 2. `ImportError: email-validator is not installed`
- **Cause:** Pydantic's `EmailStr` requires the optional `email-validator` package.
- **Fix:** `LoginRequest.email` in `backend/app/api/auth.py` uses `str` so authentication works offline with zero extra dependencies.

## 3. `Blocked request. This host ("*.trycloudflare.com") is not allowed`
- **Cause:** Vite 6 blocks unrecognized `Host` headers by default when accessed through a Cloudflare Tunnel.
- **Fix:** `allowedHosts: true` is set under `server` in `frontend/vite.config.ts`.

## 4. `502 Bad Gateway` right after `docker compose up`
- **Cause:** On the very first container boot, `titan-ai-backend` seeds PostgreSQL and trains 5 ML models (~10–15 seconds) before Uvicorn starts accepting requests.
- **Fix:** Wait ~15 seconds and refresh `http://localhost:5173/api/health`.

## 5. `docker info` fails with `pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`
- **Cause:** Docker Desktop / WSL2 Docker daemon is not running.
- **Fix:** Start Docker Desktop first, or run locally without Docker using `.\scripts\start_titan.ps1`.

## 6. Port `8000` or `5173` Already in Use
- **Cause:** Local dev servers (`uvicorn` / `vite`) and Docker containers both bind ports `8000` and `5173`.
- **Fix:** Stop local dev processes before running `docker compose up`, or run `docker compose down` before starting local dev servers.
