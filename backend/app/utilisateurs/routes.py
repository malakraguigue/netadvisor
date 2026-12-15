"""Routes de gestion des comptes, réservées à l'administrateur (US-03 : créer un compte)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.securite.dependances import exiger_admin
from app.securite.mots_de_passe import hacher
from app.utilisateurs import depot
from app.utilisateurs.schemas import NouvelUtilisateur, Utilisateur

MESSAGE_IDENTIFIANT_PRIS = "Cet identifiant est déjà utilisé. Choisissez-en un autre."

router = APIRouter(prefix="/utilisateurs", tags=["utilisateurs"], dependencies=[Depends(exiger_admin)])


@router.post("", response_model=Utilisateur, status_code=status.HTTP_201_CREATED)
def creer_utilisateur(donnees: NouvelUtilisateur, moteur: Engine = Depends(get_moteur)) -> dict:
    """Crée un compte. Le mot de passe initial n'est stocké que sous forme d'empreinte bcrypt."""
    empreinte = hacher(donnees.mot_de_passe)
    try:
        with moteur.begin() as connexion:
            return depot.creer_utilisateur(
                connexion, donnees.nom_utilisateur, donnees.nom_complet, empreinte, donnees.role
            )
    except depot.IdentifiantDejaUtilise:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=MESSAGE_IDENTIFIANT_PRIS)
    except depot.RoleInconnu:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Rôle inconnu.")


@router.get("", response_model=list[Utilisateur])
def lister_utilisateurs(moteur: Engine = Depends(get_moteur)) -> list[dict]:
    """Liste des comptes (le compte créé y apparaît aussitôt)."""
    with moteur.connect() as connexion:
        return depot.lister_utilisateurs(connexion)
