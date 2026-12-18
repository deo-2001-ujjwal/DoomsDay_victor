# One-Command Startup Script for TITAN AI (Windows PowerShell)
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "Starting TITAN AI Backend (FastAPI on port 8000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\backend'; .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000"

Write-Host "Starting TITAN AI Frontend (Vite on port 5173)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\frontend'; npm run dev"

Write-Host "TITAN AI launching at http://localhost:5173" -ForegroundColor Yellow
