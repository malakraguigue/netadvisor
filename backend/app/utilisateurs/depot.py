"""Accès à la table UTILISATEUR (compte Oracle de l'API : pas de suppression, seulement désactivation)."""
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError

from app.etl.staging import SCHEMA

# Contrainte d'unicité de l'identifiant (02_schema.sql)
CONTRAINTE_IDENTIFIANT = "UK_UTILISATEUR_NOM"


class IdentifiantDejaUtilise(Exception):
    """L'identifiant demandé appartient déjà à un compte."""


class RoleInconnu(Exception):
    """Le code de rôle n'existe pas dans la table ROLE."""


def identifiant_existe(connexion: Connection, nom_utilisateur: str) -> bool:
    """Vrai si un compte porte déjà cet identifiant, sans tenir compte des majuscules (Admin = admin)."""
    nombre = connexion.execute(
        text(f"SELECT COUNT(*) FROM {SCHEMA}.utilisateur WHERE LOWER(nom_utilisateur) = LOWER(:nom)"),
        {"nom": nom_utilisateur},
    ).scalar_one()
    return nombre > 0


def creer_utilisateur(
    connexion: Connection, nom_utilisateur: str, nom_complet: str, mot_de_passe_hash: str, code_role: str
) -> dict:
    """Insère le compte et le renvoie tel qu'il apparaît dans la liste (sans l'empreinte du mot de passe)."""
    id_role = connexion.execute(
        text(f"SELECT id_role FROM {SCHEMA}.role WHERE code = :code"), {"code": code_role}
    ).scalar()
    if id_role is None:
        raise RoleInconnu(code_role)

    if identifiant_existe(connexion, nom_utilisateur):
        raise IdentifiantDejaUtilise(nom_utilisateur)

    try:
        connexion.execute(
            text(
                f"INSERT INTO {SCHEMA}.utilisateur (nom_utilisateur, mot_de_passe_hash, nom_complet, id_role) "
                "VALUES (:nom, :hash, :nom_complet, :id_role)"
            ),
            {"nom": nom_utilisateur, "hash": mot_de_passe_hash, "nom_complet": nom_complet, "id_role": id_role},
        )
    except IntegrityError as erreur:
        # Deux créations simultanées du même identifiant : la contrainte UNIQUE d'Oracle tranche
        if CONTRAINTE_IDENTIFIANT in str(erreur.orig).upper():
            raise IdentifiantDejaUtilise(nom_utilisateur) from erreur
        raise

    return trouver_par_identifiant(connexion, nom_utilisateur)


_COLONNES = (
    "u.id_utilisateur, u.nom_utilisateur, u.nom_complet, r.code AS role, u.actif, "
    "u.date_creation, u.derniere_connexion"
)


def trouver_par_identifiant(connexion: Connection, nom_utilisateur: str) -> dict | None:
    ligne = connexion.execute(
        text(
            f"SELECT {_COLONNES} FROM {SCHEMA}.utilisateur u JOIN {SCHEMA}.role r ON r.id_role = u.id_role "
            "WHERE u.nom_utilisateur = :nom"
        ),
        {"nom": nom_utilisateur},
    ).mappings().first()
    return dict(ligne) if ligne else None


def lister_utilisateurs(connexion: Connection) -> list[dict]:
    """Tous les comptes, du plus récent au plus ancien (sans l'empreinte du mot de passe)."""
    lignes = connexion.execute(
        text(
            f"SELECT {_COLONNES} FROM {SCHEMA}.utilisateur u JOIN {SCHEMA}.role r ON r.id_role = u.id_role "
            "ORDER BY u.date_creation DESC, u.id_utilisateur DESC"
        )
    ).mappings().all()
    return [dict(ligne) for ligne in lignes]
