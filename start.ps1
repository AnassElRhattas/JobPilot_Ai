#!/usr/bin/env pwsh
# Script de démarrage rapide — JobPilot AI Phase 1
# Exécuter depuis la racine du projet : .\start.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "🚀 JobPilot AI — Démarrage" -ForegroundColor Cyan

# Vérifier que .env existe
$envFile = Join-Path $root "backend\.env"
if (-not (Test-Path $envFile)) {
    Copy-Item "$root\backend\.env.example" $envFile
    Write-Host "⚠️  .env créé depuis .env.example. Configurez DATABASE_URL avant de continuer." -ForegroundColor Yellow
    Write-Host "    Fichier : $envFile"
    exit 1
}

# Démarrer le backend en arrière-plan
Write-Host "▶ Démarrage du backend FastAPI..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; uvicorn app.main:app --reload --port 8000" -WindowStyle Normal

Start-Sleep 2

# Démarrer le frontend en arrière-plan
Write-Host "▶ Démarrage du frontend React..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; npm run dev" -WindowStyle Normal

Write-Host ""
Write-Host "✅ Les deux serveurs démarrent dans des fenêtres séparées." -ForegroundColor Green
Write-Host "   Backend  → http://localhost:8000/api/docs"
Write-Host "   Frontend → http://localhost:5173"
