"""
Script de diagnostic et test des connexions externes configurées dans le .env :
1. Base de données MySQL
2. Connexion API France Travail (OAuth 2.0 Client Credentials)
3. Connexion API Adzuna
4. Connexion Google Gemini API
5. Connexion Ollama local
"""
import os
import sys
import httpx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.config import settings

def test_mysql():
    print("\n--- 1. Test Base de données MySQL ---")
    try:
        from app.database import engine, Base
        import app.models
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
            print("  [OK] Connexion MySQL reussie !")
            tables = conn.execute(text("SHOW TABLES")).fetchall()
            print(f"  [OK] Tables presentes ({len(tables)}) : {[t[0] for t in tables]}")
    except Exception as e:
        print(f"  [ERREUR] MySQL : {e}")

def test_france_travail():
    print("\n--- 2. Test France Travail API (OAuth 2.0) ---")
    client_id = settings.france_travail_client_id
    client_secret = settings.france_travail_client_secret
    
    if not client_id or "your_" in client_id:
        print("  [IGNORÉ] Identifiants France Travail non renseignes.")
        return

    token_url = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"
    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": f"o2dsoffre api_offresdemploiv2"
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(token_url, data=data, headers=headers)
            if resp.status_code == 200:
                token_data = resp.json()
                print("  [OK] Authentification France Travail reussie !")
                print(f"       Access Token obtenu (expires in {token_data.get('expires_in', 0)}s)")
            else:
                print(f"  [INFO] Reponse France Travail ({resp.status_code}) : {resp.text}")
    except Exception as e:
        print(f"  [ERREUR] France Travail : {e}")

def test_adzuna():
    print("\n--- 3. Test Adzuna API ---")
    app_id = settings.adzuna_app_id
    app_key = settings.adzuna_api_key

    if not app_id or "your_" in app_id:
        print("  [IGNORÉ] Identifiants Adzuna non renseignes.")
        return

    url = f"https://api.adzuna.com/v1/api/jobs/fr/search/1?app_id={app_id}&app_key={app_key}&results_per_page=1&what=stage"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                print(f"  [OK] Connexion Adzuna reussie ! Total offres detectees : {data.get('count', 0)}")
            else:
                print(f"  [INFO] Reponse Adzuna ({resp.status_code}) : {resp.text}")
    except Exception as e:
        print(f"  [ERREUR] Adzuna : {e}")

def test_gemini():
    print("\n--- 4. Test Google Gemini API ---")
    api_key = settings.gemini_api_key
    if not api_key or "your_" in api_key:
        print("  [IGNORÉ] Cle API Gemini non renseignee.")
        return

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        # Tester avec gemini-1.5-flash ou gemini-2.0-flash
        model = genai.GenerativeModel("gemini-2.5-flash" if False else "gemini-1.5-flash")
        response = model.generate_content("Reponds simplement 'OK Gemini' en 2 mots.")
        print(f"  [OK] Connexion Gemini reussie ! Reponse : {response.text.strip()}")
    except Exception as e:
        print(f"  [INFO] Test Gemini alternatif ou erreur : {e}")
        try:
            # Fallback test direct REST
            with httpx.Client(timeout=10.0) as client:
                r = client.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}")
                if r.status_code == 200:
                    print("  [OK] Cle Gemini valide (acces aux modeles confirme via REST) !")
                else:
                    print(f"  [ERREUR] Cle Gemini : {r.text}")
        except Exception as e2:
            print(f"  [ERREUR] Gemini : {e2}")

def test_ollama():
    print("\n--- 5. Test Ollama Local ---")
    base_url = settings.ollama_base_url
    model = settings.ollama_model

    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(f"{base_url}/api/tags")
            if resp.status_code == 200:
                models = [m.get("name") for m in resp.json().get("models", [])]
                print(f"  [OK] Serveur Ollama actif sur {base_url} !")
                print(f"       Modeles disponibles : {models}")
                if model in models or any(model.split(':')[0] in m for m in models):
                    print(f"  [OK] Modele cible '{model}' present !")
                else:
                    print(f"  [AVERTISSEMENT] Le modele '{model}' n'est pas dans la liste des modeles charges.")
            else:
                print(f"  [INFO] Statut Ollama : {resp.status_code}")
    except Exception as e:
        print(f"  [INFO] Ollama non joignable (serveur non demarre ou URL differente) : {e}")

if __name__ == "__main__":
    print("======================================================")
    print(" Diagnostic des connexions JobPilot AI")
    print("======================================================")
    test_mysql()
    test_france_travail()
    test_adzuna()
    test_gemini()
    test_ollama()
    print("\n======================================================")
