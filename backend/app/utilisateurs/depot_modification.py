"""Modification et désactivation d'un compte (US-04) : table UTILISATEUR et journal d'audit.

Aucune suppression : l'API n'a pas ce droit sur UTILISATEUR (03_droits.sql), un compte est
désactivé.
"""

import json

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA

_COLONNES = (
    "u.id_utilisateur, u.nom_utilisateur, u.nom_complet, r.code AS role, u.actif, "
    "u.date_creation, u.derniere_connexion"
)
_FROM = f"FROM {SCHEMA}.utilisateur u JOIN {SCHEMA}.role r ON r.id_role = u.id_role"


class RoleInconnu(Exception):
    """Le code de rôle n'existe pas dans la table ROLE."""


def trouver(connexion: Connection, id_utilisateur: int) -> dict | None:
    """Compte tel qu'il apparaît dans la liste (sans l'empreinte du mot de passe)."""
    ligne = connexion.execute(
        text(f"SELECT {_COLONNES} {_FROM} WHERE u.id_utilisateur = :id"), {"id": id_utilisateur}
    ).mappings().first()
    return dict(ligne) if ligne else None


def admins_actifs(connexion: Connection) -> list[int]:
    """Identifiants des administrateurs actifs. Les lignes restent verrouillées jusqu'à la fin de
    la transaction : deux administrateurs ne peuvent pas se retirer leurs droits en même temps."""
    lignes = connexion.execute(
        text(
            f"SELECT u.id_utilisateur FROM {SCHEMA}.utilisateur u WHERE u.actif = 1 "
            f"AND u.id_role = (SELECT id_role FROM {SCHEMA}.role WHERE code = 'ADMIN') FOR UPDATE"
        )
    ).scalars().all()
    return list(lignes)


def mettre_a_jour(
    connexion: Connection, id_utilisateur: int, nom_complet: str, code_role: str, actif: bool
) -> None:
    id_role = connexion.execute(
        text(f"SELECT id_role FROM {SCHEMA}.role WHERE code = :code"), {"code": code_role}
    ).scalar()
    if id_role is None:
        raise RoleInconnu(code_role)
    connexion.execute(
        text(
            f"UPDATE {SCHEMA}.utilisateur SET nom_complet = :nom_complet, id_role = :id_role, "
            "actif = :actif WHERE id_utilisateur = :id"
        ),
        {
            "nom_complet": nom_complet,
            "id_role": id_role,
            "actif": 1 if actif else 0,
            "id": id_utilisateur,
        },
    )


def journaliser(
    connexion: Connection, id_auteur: int, action: str, id_compte: int, avant: dict, apres: dict
) -> None:
    """Trace l'action dans JOURNAL_AUDIT : qui, quoi, quand, ancienne et nouvelle valeur."""
    connexion.execute(
        text(
            f"INSERT INTO {SCHEMA}.journal_audit "
            "(id_utilisateur, action, table_concernee, id_ligne, ancienne_valeur, nouvelle_valeur) "
            "VALUES (:auteur, :action, 'UTILISATEUR', :id_ligne, :avant, :apres)"
        ),
        {
            "auteur": id_auteur,
            "action": action,
            "id_ligne": id_compte,
            "avant": json.dumps(avant, ensure_ascii=False),
            "apres": json.dumps(apres, ensure_ascii=False),
        },
    )
