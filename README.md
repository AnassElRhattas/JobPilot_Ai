# JobPilot AI — Agent de recherche de stages

> Mini-agent de recherche de stages avec analyse IA et **validation humaine obligatoire** avant chaque envoi d'email.

## Stack technique

| Couche | Technologie |
|--------|-------------|
| Backend | Python 3.11 + FastAPI |
| IA locale | Ollama + Gemma 26B |
| IA cloud | Gemini API |
| Frontend | React 18 + Vite + Tailwind CSS |
| Base de données | MySQL |
| Email | Gmail API + OAuth 2.0 |

## Prérequis

- Python 3.11+
- Node.js 18+
- MySQL (base `jobpilot_ai` créée)
- Ollama installé avec `gemma4:26b` (Phase 3)
- Clé API France Travail (Phase 2)

## Installation rapide

### 1. Base de données MySQL

```sql
CREATE DATABASE jobpilot_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. Backend

```bash
cd backend
cp .env.example .env
# Éditez .env avec vos paramètres

pip install -r requirements.txt

# Créer et appliquer les migrations
alembic revision --autogenerate -m "initial"
alembic upgrade head

# Démarrer le serveur
uvicorn app.main:app --reload --port 8000
```

API disponible sur : http://localhost:8000/api/docs

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Interface disponible sur : http://localhost:5173

## Plan de développement

| Phase | Contenu | Statut |
|-------|---------|--------|
| **1 — Fondations** | FastAPI + React + MySQL + Dashboard | ✅ Done |
| **2 — Sources** | Connecteurs France Travail & Adzuna | 🔜 |
| **3 — IA** | Matching + Ollama + Gemini | 🔜 |
| **4 — Emails** | Génération + Validation | 🔜 |
| **5 — Gmail OAuth** | Envoi authentifié | 🔜 |
| **6 — Automatisation** | Scheduler périodique | 🔜 |
| **7 — Tests** | Tests API, sécurité, déduplication | 🔜 |

## Règle de sécurité absolue

> **Aucun email n'est jamais envoyé automatiquement.**
> Le workflow est : Génération IA → Brouillon en DB → Tu lis → Tu modifies → Tu cliques "Valider" → Tu cliques "Envoyer" → Gmail API envoie.

## Endpoints API (Phase 1)

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/api/health` | Santé de l'API |
| GET/POST | `/api/profile` | Profil utilisateur |
| GET | `/api/dashboard/stats` | Statistiques |
| GET | `/api/jobs` | Liste des offres |
| POST | `/api/jobs/search/trigger` | Déclencher une recherche |
| GET | `/api/emails` | Brouillons d'emails |
| POST | `/api/emails/{id}/validate` | Valider un brouillon |
| POST | `/api/emails/{id}/send` | Envoyer (après validation) |
| GET | `/api/applications` | Candidatures |
| GET/POST | `/api/sources` | Sources API |
