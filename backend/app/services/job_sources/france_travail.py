"""
Connecteur d'offres d'emploi pour l'API France Travail (ex Pôle Emploi).
Gère l'obtention du token OAuth 2.0 et la recherche d'offres de stage.
"""
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.services.job_sources.base import BaseJobSource
from app.config import settings

class FranceTravailJobSource(BaseJobSource):
    def __init__(self, source_id: Optional[int] = None):
        super().__init__(name="France Travail", source_id=source_id)
        self.client_id = settings.france_travail_client_id
        self.client_secret = settings.france_travail_client_secret
        self.token_url = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"
        self.search_url = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"

    async def _get_access_token(self) -> Optional[str]:
        if not self.client_id or not self.client_secret or "your_" in self.client_id:
            return None

        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": f"o2dsoffre api_offresdemploiv2"
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(self.token_url, data=data, headers=headers)
                if res.status_code == 200:
                    return res.json().get("access_token")
                else:
                    print(f"[France Travail] Erreur token ({res.status_code}): {res.text}")
        except Exception as e:
            print(f"[France Travail] Erreur de connexion auth: {e}")
        return None

    async def fetch_jobs(self, keywords: List[str], locations: List[str], limit: int = 20) -> List[Dict[str, Any]]:
        token = await self._get_access_token()
        if not token:
            print("[France Travail] Aucun token disponible (identifiants invalides ou service indisponible).")
            return []

        search_mots_cles = " ".join(keywords) if keywords else "stage informatique developpeur"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json"
        }
        params = {
            "motsCles": search_mots_cles,
            "natureContrat": "FS", # FS = Formation / Stage
            "range": f"0-{min(limit, 49)}"
        }

        normalized_jobs = []
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.get(self.search_url, headers=headers, params=params)
                if res.status_code in [200, 206]:
                    data = res.json()
                    results = data.get("resultats", [])
                    for item in results:
                        ext_id = item.get("id")
                        title = item.get("intitule", "")
                        company = item.get("entreprise", {}).get("nom", "Entreprise confidentielle")
                        location = item.get("lieuTravail", {}).get("libelle", "France")
                        description = item.get("description", "")
                        source_url = item.get("origineOffre", {}).get("urlOrigine", f"https://candidat.francetravail.fr/offres/recherche/detail/{ext_id}")
                        date_str = item.get("dateCreation")

                        posted_at = None
                        if date_str:
                            try:
                                posted_at = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                            except Exception:
                                pass

                        normalized_jobs.append({
                            "external_id": ext_id,
                            "title": title,
                            "company": company,
                            "location": location,
                            "country": "France",
                            "contract_type": "Stage",
                            "duration": item.get("dureeTravailLibelleConverti", "Stage PFE"),
                            "description": description,
                            "salary": item.get("salaire", {}).get("libelle"),
                            "source_url": source_url,
                            "posted_at": posted_at,
                            "raw_data": item
                        })
                else:
                    print(f"[France Travail] Erreur API recherche ({res.status_code}): {res.text}")
        except Exception as e:
            print(f"[France Travail] Erreur requete recherche: {e}")

        return normalized_jobs
