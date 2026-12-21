"""Accès aux tables SEUIL et PARAMETRE_DETECTION (US-22), avec trace dans JOURNAL_AUDIT.

Un seuil n'est jamais supprimé (les anomalies déjà détectées y font référence) : il est désactivé.
"""

import json

from sqlalchemy import MetaData, Table, insert, text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA

_SEUIL = "id_seuil, indicateur, operateur, valeur, gravite, actif"
_ORDRE_GRAVITE = "CASE gravite WHEN 'FAIBLE' THEN 1 WHEN 'MOYENNE' THEN 2 ELSE 3 END"


def _seuil(ligne) -> dict:
    seuil = dict(ligne)
    seuil["valeur"] = float(seuil["valeur"])
    seuil["actif"] = bool(seuil["actif"])
    return seuil


def lister_seuils(connexion: Connection) -> list[dict]:
    lignes = (
        connexion.execute(
            text(
                f"SELECT {_SEUIL} FROM {SCHEMA}.seuil "
                f"ORDER BY indicateur, {_ORDRE_GRAVITE}, id_seuil"
            )
        )
        .mappings()
        .all()
    )
    return [_seuil(ligne) for ligne in lignes]


def seuils_de_l_indicateur(connexion: Connection, indicateur: str) -> list[dict]:
    """Seuils d'un indicateur, verrouillés jusqu'à la fin de la transaction : deux administrateurs
    ne peuvent pas enregistrer en même temps des seuils incohérents entre eux."""
    lignes = (
        connexion.execute(
            text(f"SELECT {_SEUIL} FROM {SCHEMA}.seuil WHERE indicateur = :indicateur FOR UPDATE"),
            {"indicateur": indicateur},
        )
        .mappings()
        .all()
    )
    return [_seuil(ligne) for ligne in lignes]


def trouver_seuil(connexion: Connection, id_seuil: int) -> dict | None:
    ligne = (
        connexion.execute(
            text(f"SELECT {_SEUIL} FROM {SCHEMA}.seuil WHERE id_seuil = :id"), {"id": id_seuil}
        )
        .mappings()
        .first()
    )
    return _seuil(ligne) if ligne else None


def creer_seuil(connexion: Connection, seuil: dict) -> int:
    """Insère un seuil actif et renvoie son identifiant (même méthode que staging.py)."""
    table = Table("seuil", MetaData(), schema=SCHEMA, autoload_with=connexion)
    valeurs = {k: seuil[k] for k in ("indicateur", "operateur", "valeur", "gravite")}
    return connexion.execute(
        insert(table).values(**valeurs).returning(table.c.id_seuil)
    ).scalar_one()


def mettre_a_jour_seuil(connexion: Connection, id_seuil: int, seuil: dict) -> None:
    connexion.execute(
        text(
            f"UPDATE {SCHEMA}.seuil SET operateur = :operateur, valeur = :valeur, "
            "gravite = :gravite, actif = :actif WHERE id_seuil = :id"
        ),
        {
            "operateur": seuil["operateur"],
            "valeur": seuil["valeur"],
            "gravite": seuil["gravite"],
            "actif": 1 if seuil["actif"] else 0,
            "id": id_seuil,
        },
    )


def lister_parametres(connexion: Connection) -> list[dict]:
    lignes = (
        connexion.execute(
            text(
                f"SELECT code, libelle, valeur, date_maj FROM {SCHEMA}.parametre_detection "
                "ORDER BY id_parametre"
            )
        )
        .mappings()
        .all()
    )
    return [{**dict(ligne), "valeur": float(ligne["valeur"])} for ligne in lignes]


def trouver_parametre(connexion: Connection, code: str) -> dict | None:
    ligne = (
        connexion.execute(
            text(
                f"SELECT code, libelle, valeur, date_maj FROM {SCHEMA}.parametre_detection "
                "WHERE code = :code FOR UPDATE"
            ),
            {"code": code},
        )
        .mappings()
        .first()
    )
    return {**dict(ligne), "valeur": float(ligne["valeur"])} if ligne else None


def mettre_a_jour_parametre(connexion: Connection, code: str, valeur: float) -> None:
    connexion.execute(
        text(
            f"UPDATE {SCHEMA}.parametre_detection SET valeur = :valeur, date_maj = SYSTIMESTAMP "
            "WHERE code = :code"
        ),
        {"valeur": valeur, "code": code},
    )


def journaliser(
    connexion: Connection,
    id_auteur: int,
    action: str,
    table: str,
    id_ligne: int | None,
    avant: dict | None,
    apres: dict,
) -> None:
    """Trace l'action dans JOURNAL_AUDIT : qui, quoi, quand, ancienne et nouvelle valeur."""
    connexion.execute(
        text(
            f"INSERT INTO {SCHEMA}.journal_audit "
            "(id_utilisateur, action, table_concernee, id_ligne, ancienne_valeur, nouvelle_valeur) "
            "VALUES (:auteur, :action, :table_concernee, :id_ligne, :avant, :apres)"
        ),
        {
            "auteur": id_auteur,
            "action": action,
            "table_concernee": table,
            "id_ligne": id_ligne,
            "avant": json.dumps(avant, ensure_ascii=False) if avant is not None else None,
            "apres": json.dumps(apres, ensure_ascii=False),
        },
    )
