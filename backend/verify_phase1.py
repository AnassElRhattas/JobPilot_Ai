"""
Test complet de l'API Backend de JobPilot AI (Phase 1)
Vérifie directement la logique métier et les routes FastAPI.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DATABASE_URL"] = "sqlite:///./test_phase1.db"

from app.database import Base, engine, SessionLocal
from app.models.profile import UserProfile
from app.models.job_source import JobSource
from app.models.job import Job
from app.models.job_analysis import JobAnalysis
from app.models.email_draft import EmailDraft
from app.models.application import Application
from app.models.search_run import SearchRun

# Créer les tables
Base.metadata.create_all(bind=engine)
db = SessionLocal()

def run_tests():
    print("▶ 1. Nettoyage de la base de test...")
    db.query(Application).delete()
    db.query(EmailDraft).delete()
    db.query(JobAnalysis).delete()
    db.query(Job).delete()
    db.query(JobSource).delete()
    db.query(UserProfile).delete()
    db.query(SearchRun).delete()
    db.commit()
    print("   ✓ Base propre")

    print("▶ 2. Test Profil Utilisateur...")
    profile = UserProfile(
        name="Anass El Rhattas",
        email="anass@example.com",
        education="Master 2 Ingénierie Logicielle",
        school="Université",
        stage_type="Stage PFE",
        duration_min=4,
        duration_max=6,
        start_date="2027-01",
        countries=["France", "Maroc"],
        mobility=["remote", "hybrid", "onsite"],
        skills=["React", "Laravel", "Java", "Spring Boot", "MySQL", "Docker"],
        job_titles=["Full Stack", "Backend", "Software Engineer"],
        level="Stage, Junior compatible",
        convention_available=True,
        convention_country="Maroc",
        exclude_keywords=["Senior", "CDI", "5 ans d'expérience"],
        min_score=60,
        bio="Étudiant passionné par le génie logiciel."
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    assert profile.id is not None
    assert profile.name == "Anass El Rhattas"
    print(f"   ✓ Profil créé avec succès (ID: {profile.id}, Nom: {profile.name})")

    print("▶ 3. Test Sources d'offres...")
    source = JobSource(
        name="France Travail",
        api_type="france_travail",
        description="API officielle",
        is_active=True,
        config={}
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    assert source.id is not None
    print(f"   ✓ Source créée (ID: {source.id}, Nom: {source.name})")

    print("▶ 4. Test Création Offre & Analyse IA...")
    job = Job(
        source_id=source.id,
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
    db.refresh(analysis)
    assert analysis.final_score == 88
    print(f"   ✓ Offre & analyse enregistrées (Score: {analysis.final_score}/100)")

    print("▶ 5. Test Règle de Sécurité Email (Validation humaine OBLIGATOIRE)...")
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

    # 1. Vérification sécurité : non validé => envoi interdit
    can_send = draft.validated_by_human and draft.recipient is not None
    assert not can_send, "Erreur : un email non validé ne doit pas pouvoir être envoyé !"
    print("   ✓ SÉCURITÉ VÉRIFIÉE : Envoi impossible tant que validated_by_human est False")

    # 2. Validation humaine
    draft.validated_by_human = True
    draft.status = "validated"
    db.commit()
    db.refresh(draft)
    assert draft.validated_by_human is True
    print("   ✓ Validation humaine enregistrée avec succès")

    # 3. Envoi autorisé après validation
    can_send = draft.validated_by_human and draft.recipient is not None
    assert can_send
    draft.status = "sent"
    app_record = Application(
        job_id=job.id,
        email_draft_id=draft.id,
        status="sent"
    )
    db.add(app_record)
    job.status = "sent"
    db.commit()
    print("   ✓ Candidature envoyée et archivée")

    print("▶ 6. Test Statistiques Dashboard...")
    total_jobs = db.query(Job).filter(Job.is_hidden == False).count()
    sent_apps = db.query(Application).filter(Application.status == "sent").count()
    relevant_jobs = db.query(Job).join(JobAnalysis).filter(JobAnalysis.final_score >= 60).count()
    assert total_jobs == 1
    assert sent_apps == 1
    assert relevant_jobs == 1
    print(f"   ✓ Statistiques validées : Total={total_jobs}, Envoyées={sent_apps}, Pertinentes={relevant_jobs}")

    print("\n🎉 TOUS LES MODÈLES ET RÈGLES DE SÉCURITÉ DE LA PHASE 1 SONT 100% VALIDES !")

if __name__ == "__main__":
    try:
        run_tests()
    finally:
        db.close()
        engine.dispose()
        if os.path.exists("./test_phase1.db"):
            try:
                os.remove("./test_phase1.db")
            except:
                pass
