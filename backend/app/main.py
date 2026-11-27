"""
Point d'entrée principal de l'application FastAPI — JobPilot AI Backend
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import profile, jobs, emails, applications, sources, dashboard, email_settings
from app.routers import gmail_oauth

app = FastAPI(
    title="JobPilot AI",
    description="Agent de recherche de stages avec validation humaine obligatoire",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────
app.include_router(profile.router)
app.include_router(jobs.router)
app.include_router(emails.router)
app.include_router(applications.router)
app.include_router(sources.router)
app.include_router(dashboard.router)
app.include_router(email_settings.router)
app.include_router(gmail_oauth.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "JobPilot AI", "version": "0.1.0"}


@app.get("/")
def root():
    return {"message": "JobPilot AI API — Voir /api/docs pour la documentation"}
