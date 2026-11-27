import os
os.environ["DATABASE_URL"] = "sqlite:///./test_jobpilot.db"

import asyncio
import httpx
from app.main import app
from app.database import Base, engine, SessionLocal
from app.models.job_source import JobSource
from app.models.job import Job
from app.models.job_analysis import JobAnalysis
from app.models.email_draft import EmailDraft

# Initialiser les tables
Base.metadata.create_all(bind=engine)

async def run_all_tests():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        print("▶ 1. Test Health Check...")
        r = await client.get("/api/health")
        assert r.status_code == 200, f"Health check failed: {r.text}"
        assert r.json()["status"] == "ok"
        print("   ✓ Health check OK")

        print("▶ 2. Test Profil Utilisateur (Create & Get)...")
        profile_payload = {
            "name": "Anass El Rhattas",
            "email": "anass@example.com",
            "education": "Master 2 Ingénierie Logicielle",
            "school": "Université",
            "stage_type": "Stage PFE",
            "duration_min": 4,
            "duration_max": 6,
            "start_date": "2027-01",
            "countries": ["France", "Maroc"],
            "mobility": ["remote", "hybrid", "onsite"],
            "skills": ["React", "Laravel", "Java", "Spring Boot", "MySQL", "Docker"],
            "job_titles": ["Full Stack", "Backend", "Software Engineer"],
            "level": "Stage, Junior compatible",
            "convention_available": True,
            "convention_country": "Maroc",
            "exclude_keywords": ["Senior", "CDI", "5 ans d'expérience"],
            "min_score": 60,
            "bio": "Étudiant passionné par le génie logiciel."
        }
        r = await client.post("/api/profile", json=profile_payload)
        assert r.status_code == 201, f"Create profile failed: {r.text}"
        profile_id = r.json()["id"]
        print(f"   ✓ Profil créé (ID: {profile_id})")

        r = await client.get("/api/profile")
        assert r.status_code == 200
        assert r.json()["name"] == "Anass El Rhattas"
        print("   ✓ Récupération profil OK")

        print("▶ 3. Test Sources d'offres...")
        source_payload = {
            "name": "France Travail",
            "api_type": "france_travail",
            "description": "API officielle",
            "is_active": True,
            "config": {}
        }
        r = await client.post("/api/sources", json=source_payload)
        assert r.status_code == 201
        source_id = r.json()["id"]
        print(f"   ✓ Source créée (ID: {source_id})")

        r = await client.get("/api/sources")
        assert r.status_code == 200
        assert len(r.json()) >= 1
        print("   ✓ Liste des sources OK")

        print("▶ 4. Test Création Offre & Analyse...")
        db = SessionLocal()
        job = Job(
            source_id=source_id,
            external_id="FT-12345",
            title="Stage Développeur Full Stack React / Laravel",
            company="TechCorp Innovation",
            location="Paris (Hybride)",
            country="France",
            contract_type="Stage",
            duration="6 mois",
            description="Recherche stagiaire PFE pour développement React et API REST.",
            source_url="https://francetravail.fr/offres/12345",
            status="new"
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        analysis = JobAnalysis(
            job_id=job.id,
            deterministic_score=85,
            ai_score=90,
            final_score=88,
            recommendation="apply",
            summary="Très bon profil pour ce stage.",
            matched_skills=["React", "Laravel", "REST API"],
            missing_skills=["Docker"],
            ai_engine="ollama",
            ai_model="gemma4:26b"
        )
        db.add(analysis)
        db.commit()
        db.close()
        print(f"   ✓ Offre insérée avec score 88 (Job ID: {job.id})")

        print("▶ 5. Test Listing Offres...")
        r = await client.get("/api/jobs")
        assert r.status_code == 200
        res = r.json()
        assert res["total"] >= 1
        assert res["items"][0]["title"] == "Stage Développeur Full Stack React / Laravel"
        print("   ✓ Offres listées avec succès")

        print("▶ 6. Test Règle de Sécurité Email (Validation humaine OBLIGATOIRE)...")
        db = SessionLocal()
        draft = EmailDraft(
            job_id=job.id,
            recipient="recrutement@techcorp.fr",
            subject="Candidature Stage Développeur Full Stack – PFE",
            body="Bonjour,\n\nActuellement en Master 2...",
            status="draft",
            validated_by_human=False
        )
        db.add(draft)
        db.commit()
        db.refresh(draft)
        draft_id = draft.id
        db.close()

        # Tentative d'envoi SANS validation préalable -> Doit échouer avec code 403
        r = await client.post(f"/api/emails/{draft_id}/send")
        assert r.status_code == 403, f"Sécurité échouée : l'email a pu être envoyé sans validation ! (Code {r.status_code})"
        print("   ✓ SÉCURITÉ VÉRIFIÉE : L'envoi direct sans validation humaine est bloqué (403 Forbidden)")

        # Validation humaine explicite
        r = await client.post(f"/api/emails/{draft_id}/validate", json={"confirmed": True})
        assert r.status_code == 200
        assert r.json()["validated_by_human"] is True
        print("   ✓ Validation humaine enregistrée")

        # Maintenant l'envoi doit réussir
        r = await client.post(f"/api/emails/{draft_id}/send")
        assert r.status_code == 200
        assert r.json()["status"] == "sent"
        print("   ✓ Envoi validé et candidature enregistrée")

        print("▶ 7. Test Dashboard Stats...")
        r = await client.get("/api/dashboard/stats")
        assert r.status_code == 200
        stats = r.json()
        assert stats["total_jobs"] >= 1
        assert stats["applications_sent"] >= 1
        print(f"   ✓ Stats dashboard : {stats}")

    print("\n🎉 TOUS LES TESTS DE LA PHASE 1 ONT RÉUSSI AVEC SUCCÈS !")

if __name__ == "__main__":
    asyncio.run(run_all_tests())
    if os.path.exists("./test_jobpilot.db"):
        try:
            os.remove("./test_jobpilot.db")
        except:
            pass
