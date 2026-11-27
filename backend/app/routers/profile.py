"""
Route : Profil utilisateur
CRUD complet pour gérer le profil de recherche de stage.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import UserProfile
from app.schemas import UserProfileCreate, UserProfileUpdate, UserProfileResponse, MessageResponse

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("", response_model=UserProfileResponse)
def get_profile(db: Session = Depends(get_db)):
    """Récupère le profil actif."""
    profile = db.query(UserProfile).filter(UserProfile.is_active == True).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Aucun profil trouvé. Créez-en un d'abord.")
    return profile


@router.post("", response_model=UserProfileResponse, status_code=201)
def create_profile(data: UserProfileCreate, db: Session = Depends(get_db)):
    """Crée un nouveau profil (désactive les anciens)."""
    # Désactiver les profils existants
    db.query(UserProfile).update({"is_active": False})

    profile = UserProfile(**data.model_dump())
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.put("/{profile_id}", response_model=UserProfileResponse)
def update_profile(profile_id: int, data: UserProfileUpdate, db: Session = Depends(get_db)):
    """Met à jour un profil existant."""
    profile = db.query(UserProfile).filter(UserProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profil introuvable")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(profile, key, value)

    db.commit()
    db.refresh(profile)
    return profile


@router.delete("/{profile_id}", response_model=MessageResponse)
def delete_profile(profile_id: int, db: Session = Depends(get_db)):
    """Supprime un profil."""
    profile = db.query(UserProfile).filter(UserProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profil introuvable")

    db.delete(profile)
    db.commit()
    return {"message": "Profil supprimé avec succès", "success": True}
