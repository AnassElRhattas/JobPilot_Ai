"""
Service d'orchestration de recherche :
1. Interroge les connecteurs actifs (Adzuna, France Travail).
2. Applique la déduplication.
3. Calcule un premier score déterministe basé sur le profil utilisateur.
4. Enregistre les offres et met à jour search_runs.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.job_source import JobSource
from app.models.job import Job
from app.models.job_analysis import JobAnalysis
from app.models.profile import UserProfile
from app.models.search_run import SearchRun
from app.services.job_sources.adzuna import AdzunaJobSource
from app.services.job_sources.france_travail import FranceTravailJobSource
from app.services.deduplication import DeduplicationService

class JobCollectorService:
    @staticmethod
    def calculate_deterministic_score(job: Dict[str, Any], profile: Optional[UserProfile]) -> int:
        if not profile:
            return 50

        score = 50
        text = f"{job.get('title', '')} {job.get('description', '')}".lower()

        # 1. Compétences (+5 par compétence détectée, max +30)
        skills_matched = 0
        for s in (profile.skills or []):
            if s.lower() in text:
                skills_matched += 1
        score += min(skills_matched * 6, 30)

        # 2. Intitulés de poste ciblés (+15)
        for t in (profile.job_titles or []):
            if t.lower() in job.get('title', '').lower():
                score += 15
                break

        # 3. Mots clés d'exclusion (-40)
        for excl in (profile.exclude_keywords or []):
            if excl.lower() in text:
                score -= 30
                break

        # 4. Type de contrat (+10 si stage/internship explicitement)
        if any(w in text for w in ["stage", "intern", "stagiaire", "pfe"]):
            score += 10

        return max(0, min(100, score))

    @classmethod
    async def run_search(cls, db: Session, run_id: int):
        run = db.query(SearchRun).filter(SearchRun.id == run_id).first()
        if not run:
            return

        profile = db.query(UserProfile).filter(UserProfile.is_active == True).first()
        keywords = profile.job_titles if (profile and profile.job_titles) else ["developpeur", "full stack"]
        locations = profile.countries if (profile and profile.countries) else ["France"]

        # Initialiser ou récupérer les sources en base
        sources = db.query(JobSource).filter(JobSource.is_active == True).all()
        if not sources:
            # Créer automatiquement Adzuna et France Travail si absentes
            adzuna_src = JobSource(name="Adzuna", api_type="adzuna", is_active=True)
            ft_src = JobSource(name="France Travail", api_type="france_travail", is_active=True)
            db.add_all([adzuna_src, ft_src])
            db.commit()
            sources = [adzuna_src, ft_src]

        total_fetched = 0
        total_new = 0
        total_duplicates = 0
        sources_used = []

        for src in sources:
            connector = None
            if src.api_type == "adzuna":
                connector = AdzunaJobSource(source_id=src.id)
            elif src.api_type == "france_travail":
                connector = FranceTravailJobSource(source_id=src.id)

            if not connector:
                continue

            sources_used.append(src.name)
            try:
                raw_jobs = await connector.fetch_jobs(keywords=keywords, locations=locations, limit=25)
                src.total_jobs_fetched += len(raw_jobs)
                src.last_jobs_count = len(raw_jobs)
                src.last_run_at = datetime.now(timezone.utc)
                src.last_run_status = "success"
                total_fetched += len(raw_jobs)

                for item in raw_jobs:
                    # Déduplication
                    is_dup = DeduplicationService.is_duplicate(
                        db=db,
                        source_id=src.id,
                        external_id=item["external_id"],
                        title=item["title"],
                        company=item["company"]
                    )

                    if is_dup:
                        total_duplicates += 1
                        continue

                    # Création de l'offre
                    job_record = Job(
                        source_id=src.id,
                        external_id=str(item["external_id"]),
                        source_url=item.get("source_url"),
                        title=item.get("title") or "Offre de stage",
                        company=item.get("company"),
                        location=item.get("location"),
                        country=item.get("country", "France"),
                        contract_type=item.get("contract_type", "Stage"),
                        duration=item.get("duration", "4 à 6 mois"),
                        description=item.get("description"),
                        salary=item.get("salary"),
                        posted_at=item.get("posted_at"),
                        raw_data=item.get("raw_data"),
                        status="analyzed"
                    )
                    db.add(job_record)
                    db.flush()

                    # Scoring initial
                    score = cls.calculate_deterministic_score(item, profile)
                    analysis = JobAnalysis(
                        job_id=job_record.id,
                        deterministic_score=score,
                        final_score=score,
                        recommendation="apply" if score >= 70 else ("maybe" if score >= 50 else "skip"),
                        summary=f"Offre détectée avec compatibilité estimée à {score}%.",
                        matched_skills=[s for s in (profile.skills if profile else []) if s.lower() in (item.get("description", "") + item.get("title", "")).lower()],
                        ai_engine="deterministic",
                        ai_model="rule-based-v1"
                    )
                    db.add(analysis)
                    db.flush()

                    # Génération automatique du brouillon d'email si l'offre dépasse le score minimum
                    min_score_target = profile.min_score if (profile and profile.min_score) else 60
                    if score >= min_score_target:
                        try:
                            from app.services.email_generator import EmailGeneratorService
                            EmailGeneratorService.create_draft_for_job(db=db, job=job_record, profile=profile)
                        except Exception as eg_err:
                            print(f"[Collector] Avertissement génération email: {eg_err}")

                    total_new += 1

            except Exception as e:
                src.last_run_status = "error"
                src.error_message = str(e)
                print(f"[Collector] Erreur avec {src.name}: {e}")

        # Clôturer search_run
        run.status = "success"
        run.jobs_fetched = total_fetched
        run.jobs_new = total_new
        run.jobs_duplicates = total_duplicates
        run.sources_used = sources_used
        run.completed_at = datetime.now(timezone.utc)
        run.duration_seconds = int((run.completed_at - run.started_at.replace(tzinfo=timezone.utc if run.started_at.tzinfo is None else None)).total_seconds()) if run.started_at else 1

        db.commit()
