"""Lecture des comptes pour la connexion (US-01)."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA

_COLONNES = (
    "u.id_utilisateur, u.nom_utilisateur, u.nom_complet, u.mot_de_passe_hash, u.actif, "
    "r.code AS role"
)
_FROM = f"FROM {SCHEMA}.utilisateur u JOIN {SCHEMA}.role r ON r.id_role = u.id_role"


def trouver_pour_connexion(connexion: Connection, nom_utilisateur: str) -> dict | None:
    """Compte avec son empreinte de mot de passe. Identifiant sans tenir compte des majuscules,
    comme le contrôle d'unicité à la création (US-03)."""
    ligne = connexion.execute(
        text(f"SELECT {_COLONNES} {_FROM} WHERE LOWER(u.nom_utilisateur) = LOWER(:nom)"),
        {"nom": nom_utilisateur},
    ).mappings().first()
    return dict(ligne) if ligne else None


def trouver_par_id(connexion: Connection, id_utilisateur: int) -> dict | None:
    ligne = connexion.execute(
        text(f"SELECT {_COLONNES} {_FROM} WHERE u.id_utilisateur = :id"),
        {"id": id_utilisateur},
    ).mappings().first()
    return dict(ligne) if ligne else None


def noter_connexion(connexion: Connection, id_utilisateur: int) -> None:
    """Met à jour la date de dernière connexion (affichée dans la liste des comptes)."""
    connexion.execute(
        text(
            f"UPDATE {SCHEMA}.utilisateur SET derniere_connexion = SYSTIMESTAMP "
            "WHERE id_utilisateur = :id"
        ),
        {"id": id_utilisateur},
    )
