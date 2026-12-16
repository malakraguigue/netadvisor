"""Données échangées par les routes /auth."""

from pydantic import BaseModel


class Identifiants(BaseModel):
    nom_utilisateur: str
    mot_de_passe: str


class UtilisateurConnecte(BaseModel):
    id_utilisateur: int
    nom_utilisateur: str
    nom_complet: str
    role: str


class Session(BaseModel):
    """Réponse de la connexion : le jeton à envoyer dans « Authorization: Bearer ... »."""

    jeton: str
    type: str = "bearer"
    expire_dans: int  # secondes
    utilisateur: UtilisateurConnecte
