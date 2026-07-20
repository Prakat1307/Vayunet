# VayuNet — One-click launcher (PowerShell)
# Usage: .\run.ps1
# Starts backend (port 8000) and frontend (port 5173) in separate windows

$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "🌫️  VayuNet Launcher" -ForegroundColor Cyan
Write-Host "=============================" -ForegroundColor DarkGray

# Check for .env
$envFile = Join-Path $ROOT ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "⚠️  No .env file found. Copying from .env.example..." -ForegroundColor Yellow
    Copy-Item (Join-Path $ROOT ".env.example") $envFile
    Write-Host "   Edit $envFile and add your API keys, then re-run this script." -ForegroundColor Yellow
    Write-Host "   The app will still work in cached/demo mode without keys." -ForegroundColor DarkGray
}

# Load .env into current session
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]+)=(.+)\s*$') {
        $key = $matches[1].Trim()
        $val = $matches[2].Trim()
        [System.Environment]::SetEnvironmentVariable($key, $val, "Process")
    }
}

Write-Host ""
Write-Host "Starting Backend (FastAPI on :8000)..." -ForegroundColor Green

# Start backend in a new PowerShell window
$backendDir = Join-Path $ROOT "backend"
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$backendDir'; python -m uvicorn main:app --reload --port 8000 --host 0.0.0.0"
) -WindowStyle Normal

Start-Sleep -Seconds 3

Write-Host "Starting Frontend (Vite on :5173)..." -ForegroundColor Green

# Start frontend in a new PowerShell window
$frontendDir = Join-Path $ROOT "frontend"
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$frontendDir'; npm run dev"
) -WindowStyle Normal

Start-Sleep -Seconds 2

Write-Host ""
Write-Host "✅ VayuNet is starting up!" -ForegroundColor Green
Write-Host ""
Write-Host "   Frontend:  http://localhost:5173" -ForegroundColor Cyan
Write-Host "   API Docs:  http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "   Health:    http://localhost:8000/api/health" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press any key to open the browser..." -ForegroundColor DarkGray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
Start-Process "http://localhost:5173"
