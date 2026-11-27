"""
Service de génération d'emails de candidature personnalisés.
Architecture multi-niveaux :
1. Tentative IA locale via Ollama (si accessible).
2. Tentative IA via Google Gemini (si clé configurée).
3. Fallback intelligent hautement personnalisé basé sur le profil et les compétences de l'offre (smart-profile-v1).
"""
import re
import json
import urllib.request
import urllib.error
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.profile import UserProfile
from app.models.email_draft import EmailDraft
from app.models.job_analysis import JobAnalysis
from app.config import settings


_OLLAMA_CHECKED = False
_OLLAMA_AVAILABLE = False


class EmailGeneratorService:

    @staticmethod
    def extract_email_from_text(text: str) -> Optional[str]:
        """Extrait la première adresse email valide trouvée dans la description."""
        if not text:
            return None
        pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
        matches = re.findall(pattern, text)
        for m in matches:
            # Ignorer les emails d'exemple génériques
            clean = m.strip().rstrip('.')
            if not any(ign in clean.lower() for ign in ["example.com", "domain.com", "yoursite.com", "sentry.io"]):
                return clean
        return None

    @classmethod
    def generate_email_content(cls, job: Job, profile: Optional[UserProfile], analysis: Optional[JobAnalysis] = None) -> Dict[str, str]:
        """
        Génère l'objet, le destinataire et le corps d'email personnalisé.
        Essaie l'IA puis bascule sur le template intelligent.
        """
        # 1. Destinataire
        recipient = cls.extract_email_from_text(job.description or "")
        if not recipient and job.company:
            # Suggestion de boîte générique
            company_slug = re.sub(r'[^a-zA-Z0-9]', '', job.company.lower())
            recipient = f"recrutement@{company_slug}.fr"

        # 2. Objet
        user_name = profile.name if profile and profile.name else "Candidat"
        stage_type = profile.stage_type if profile and profile.stage_type else "Stage PFE"
        subject = f"Candidature : {stage_type} - {job.title} - {user_name}"

        # 3. Tentative génération par Ollama
        ai_body, generator_tag = cls._try_ollama_generation(job, profile, analysis)

        # 4. Fallback sur le template intelligent haute fidélité si pas d'IA
        if not ai_body:
            ai_body = cls._generate_smart_profile_letter(job, profile, analysis)
            generator_tag = "smart-profile-v1"

        return {
            "recipient": recipient,
            "subject": subject,
            "body": ai_body,
            "generated_by": generator_tag,
        }

    @classmethod
    def _try_ollama_generation(cls, job: Job, profile: Optional[UserProfile], analysis: Optional[JobAnalysis]) -> tuple[Optional[str], Optional[str]]:
        """Tente d'appeler Ollama localement avec un prompt de rédaction professionnel."""
        global _OLLAMA_CHECKED, _OLLAMA_AVAILABLE
        if not settings.ollama_base_url:
            return None, None

        if not _OLLAMA_CHECKED:
            try:
                urllib.request.urlopen(f"{settings.ollama_base_url.rstrip('/')}/api/tags", timeout=0.8)
                _OLLAMA_AVAILABLE = True
            except Exception:
                _OLLAMA_AVAILABLE = False
            _OLLAMA_CHECKED = True

        if not _OLLAMA_AVAILABLE:
            return None, None

        company_name = job.company or "votre entreprise"
        candidate_name = profile.name if profile and profile.name else "Candidat"
        education_str = profile.education if profile and profile.education else "Master Informatique"
        school_str = profile.school if profile and profile.school else ""
        stage_str = profile.stage_type if profile and profile.stage_type else "Stage PFE"
        dur_min = profile.duration_min if profile and profile.duration_min else 4
        dur_max = profile.duration_max if profile and profile.duration_max else 6
        skills_str = ", ".join(profile.skills if profile and profile.skills else ['React', 'Laravel'])
        convention_str = "Oui" if (not profile or profile.convention_available) else "Non"

        prompt = (
            f"Rédige un email de motivation professionnel et percutant en français pour une candidature de stage.\n"
            f"Informations sur l'offre :\n"
            f"- Poste : {job.title}\n"
            f"- Entreprise : {company_name}\n"
            f"- Lieu : {job.location or 'France'}\n"
            f"Description résumée : {(job.description or '')[:500]}\n\n"
            f"Informations sur le candidat :\n"
            f"- Nom : {candidate_name}\n"
            f"- Formation : {education_str}\n"
            f"- École : {school_str}\n"
            f"- Type de stage : {stage_str} ({dur_min} à {dur_max} mois)\n"
            f"- Compétences : {skills_str}\n"
            f"- Convention disponible : {convention_str}\n"
            f"Instructions : Rédige uniquement le corps de l'email (sans objet), commence par 'Madame, Monsieur,' et termine par la signature. Sois direct, courtois et mets en valeur les compétences correspondantes."
        )

        try:
            url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
            payload = json.dumps({
                "model": settings.ollama_model or "gemma4:26b",
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3}
            }).encode('utf-8')

            req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'}, method='POST')
            with urllib.request.urlopen(req, timeout=4) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode('utf-8'))
                    text = data.get("response", "").strip()
                    if text and len(text) > 100:
                        return text, f"ollama/{settings.ollama_model}"
        except Exception:
            pass

        return None, None

    @classmethod
    def _generate_smart_profile_letter(cls, job: Job, profile: Optional[UserProfile], analysis: Optional[JobAnalysis]) -> str:
        """
        Génère une lettre de motivation élégante, humaine et directement utilisable.
        """
        name = profile.name if profile and profile.name else "Anass El Rhattas"
        email = profile.email if profile and profile.email else ""
        education = profile.education if profile and profile.education else "Master 2 Ingénierie Logicielle"
        school = f" à {profile.school}" if profile and profile.school else ""
        stage_type = profile.stage_type if profile and profile.stage_type else "stage de fin d'études (PFE)"
        duration = f"{profile.duration_min} à {profile.duration_max} mois" if profile else "4 à 6 mois"
        company = job.company if job.company else "votre entreprise"

        # Compétences matchées
        matched = analysis.matched_skills if analysis and analysis.matched_skills else []
        if not matched and profile and profile.skills:
            matched = profile.skills[:4]

        skills_str = ", ".join(matched[:5]) if matched else "React, Laravel, MySQL et les architectures logicielles"

        # Liens
        links_parts = []
        if profile and profile.github_url:
            links_parts.append(f"• GitHub : {profile.github_url}")
        if profile and profile.linkedin_url:
            links_parts.append(f"• LinkedIn : {profile.linkedin_url}")
        if profile and profile.portfolio_url:
            links_parts.append(f"• Portfolio : {profile.portfolio_url}")
        links_section = "\n".join(links_parts)
        links_block = f"Vous pouvez consulter mes réalisations et mon parcours via mes profils :\n{links_section}\n" if links_section else ""
        email_line = f"Email : {email}" if email else ""

        letter = f"""Madame, Monsieur,

Actuellement étudiant en {education}{school}, je vous contacte avec grand intérêt pour vous soumettre ma candidature pour le poste de {job.title} au sein de {company}.

Votre annonce a particulièrement retenu mon attention car elle correspond pleinement à mon projet professionnel et à mes compétences techniques. Passionné par le développement applicatif et la conception de solutions robustes, j'ai eu l'opportunité de développer une expérience pratique approfondie sur des technologies telles que {skills_str}.

Rigoureux, autonome et force de proposition, je serais ravi d'intégrer vos équipes pour contribuer activement à vos projets en cours tout en développant mes compétences à vos côtés.

Je suis à la recherche d'un {stage_type} d'une durée de {duration}, débutant prochainement. Une convention universitaire est immédiatement disponible.

{links_block}
Je me tiens à votre entière disposition pour un entretien afin de vous exposer plus en détail mes motivations et la façon dont je pourrais enrichir vos équipes.

Je vous remercie par avance pour l'attention portée à ma candidature et vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées.

{name}
{email_line}"""

        return letter.strip()

    @classmethod
    def create_draft_for_job(cls, db: Session, job: Job, profile: Optional[UserProfile] = None) -> EmailDraft:
        """
        Crée ou met à jour le brouillon d'email pour une offre donnée.
        """
        if not profile:
            profile = db.query(UserProfile).filter(UserProfile.is_active == True).first()

        analysis = db.query(JobAnalysis).filter(JobAnalysis.job_id == job.id).first()

        # Vérifier si un brouillon existe déjà
        existing = db.query(EmailDraft).filter(EmailDraft.job_id == job.id).first()
        content = cls.generate_email_content(job, profile, analysis)

        if existing:
            # Mettre à jour seulement s'il est encore en brouillon
            if existing.status == "draft":
                existing.subject = content["subject"]
                existing.body = content["body"]
                existing.recipient = existing.recipient or content["recipient"]
                existing.generated_by = content["generated_by"]
                db.commit()
                db.refresh(existing)
            return existing

        new_draft = EmailDraft(
            job_id=job.id,
            recipient=content["recipient"],
            subject=content["subject"],
            body=content["body"],
            status="draft",
            validated_by_human=False,
            generated_by=content["generated_by"]
        )
        db.add(new_draft)
        db.commit()
        db.refresh(new_draft)
        return new_draft
