"""Module auth : connexion par identifiant et mot de passe, jeton JWT (US-01)."""

from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import Engine

from app.auth import depot
from app.auth.jetons import creer_jeton, duree_session_secondes
from app.auth.schemas import Identifiants, Session
from app.base_de_donnees import get_moteur
from app.securite.dependances import utilisateur_courant
from app.securite.mots_de_passe import hacher, verifier

# Même message pour un identifiant inconnu et un mot de passe faux : on ne révèle pas
# quels identifiants existent.
MESSAGE_IDENTIFIANTS_INVALIDES = "Identifiant ou mot de passe incorrect."
MESSAGE_COMPTE_DESACTIVE = "Ce compte est désactivé. Contactez l'administrateur."
MESSAGE_SESSION_TERMINEE = "Votre session a pris fin. Reconnectez-vous."

router = APIRouter(prefix="/auth", tags=["auth"])


@lru_cache
def _empreinte_factice() -> str:
    """Empreinte comparée quand l'identifiant n'existe pas : la réponse prend alors le même temps
    qu'avec un mot de passe faux, ce qui ne permet pas de deviner les identifiants."""
    return hacher("compte-inexistant")


def _mot_de_passe_correct(mot_de_passe: str, empreinte: str) -> bool:
    try:
        return verifier(mot_de_passe, empreinte)
    except ValueError:  # empreinte mal formée en base
        return False


def _session(compte: dict) -> dict:
    return {
        "jeton": creer_jeton(compte["id_utilisateur"], compte["nom_utilisateur"], compte["role"]),
        "expire_dans": duree_session_secondes(),
        "utilisateur": {
            "id_utilisateur": compte["id_utilisateur"],
            "nom_utilisateur": compte["nom_utilisateur"],
            "nom_complet": compte["nom_complet"],
            "role": compte["role"],
        },
    }


@router.post("/login", response_model=Session)
def se_connecter(identifiants: Identifiants, moteur: Engine = Depends(get_moteur)) -> dict:
    """Vérifie le mot de passe (bcrypt) et renvoie un jeton JWT contenant le rôle."""
    with moteur.begin() as connexion:
        compte = depot.trouver_pour_connexion(connexion, identifiants.nom_utilisateur.strip())
        empreinte = compte["mot_de_passe_hash"] if compte else _empreinte_factice()
        if not _mot_de_passe_correct(identifiants.mot_de_passe, empreinte) or compte is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=MESSAGE_IDENTIFIANTS_INVALIDES)
        if not compte["actif"]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail=MESSAGE_COMPTE_DESACTIVE)
        depot.noter_connexion(connexion, compte["id_utilisateur"])
    return _session(compte)


@router.post("/renouveler", response_model=Session)
def renouveler(
    utilisateur: dict = Depends(utilisateur_courant), moteur: Engine = Depends(get_moteur)
) -> dict:
    """Nouveau jeton pour un utilisateur actif. Le compte est relu : un compte désactivé
    ou supprimé entre-temps perd sa session."""
    with moteur.connect() as connexion:
        compte = depot.trouver_par_id(connexion, utilisateur["id_utilisateur"])
    if compte is None or not compte["actif"]:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail=MESSAGE_SESSION_TERMINEE,
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _session(compte)
