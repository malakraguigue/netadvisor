"""ETL, étape LOAD (début) : placer les lignes lues dans la table de staging STG_KPI."""
import os

import pandas as pd
from sqlalchemy import Engine, MetaData, Table, create_engine, insert, select
from sqlalchemy.engine import URL, Connection

from app.etl.indicateurs import score_qos

SCHEMA = "netadvisor_owner"
COLONNES_NOMBRES = ["trafic_go", "taux_coupure_pct", "debit_mbps", "latence_ms", "disponibilite_pct"]
FORMAT_DATE = "ISO8601"  # AAAA-MM-JJ, avec ou sans heure (HH:MM ou HH:MM:SS)


def creer_moteur() -> Engine:
    """Connexion Oracle avec le compte de l'API. Les réglages viennent de l'environnement (.env)."""
    url = URL.create(
        "oracle+oracledb",
        username="netadvisor_app",
        password=os.environ["NETADVISOR_APP_PASSWORD"],
        host=os.environ.get("ORACLE_HOST", "localhost"),
        port=int(os.environ.get("ORACLE_PORT", "1521")),
        query={"service_name": "FREEPDB1"},
    )
    return create_engine(url)


def preparer_lignes(df: pd.DataFrame, id_import: int) -> list[dict]:
    """Convertit le tableau lu (tout en texte) en lignes prêtes pour STG_KPI.

    Dates en datetime, nombres en float, cellules vides en None (NULL).
    Ajoute score_qos, le score de qualité de service de la ligne (RG-KPI-05).
    """
    lignes = df.copy()
    lignes["date_mesure"] = pd.to_datetime(lignes["date_mesure"], format=FORMAT_DATE, errors="coerce")
    for nom in COLONNES_NOMBRES:
        lignes[nom] = pd.to_numeric(lignes[nom], errors="coerce")
    lignes["score_qos"] = score_qos(lignes)
    lignes = lignes.astype(object).where(lignes.notna(), None)
    lignes["id_import"] = id_import
    return lignes.to_dict(orient="records")


def creer_import(connexion: Connection, nom_fichier: str, id_utilisateur: int) -> int:
    """Crée la ligne d'historique de l'import (statut EN_COURS) et renvoie son identifiant."""
    table = Table("import_fichier", MetaData(), schema=SCHEMA, autoload_with=connexion)
    resultat = connexion.execute(
        insert(table)
        .values(nom_fichier=nom_fichier, id_utilisateur=id_utilisateur)
        .returning(table.c.id_import)
    )
    return resultat.scalar_one()


def charger_staging(connexion: Connection, id_import: int, df: pd.DataFrame) -> int:
    """Insère les lignes dans STG_KPI en un seul envoi groupé. Renvoie le nombre de lignes."""
    table = Table("stg_kpi", MetaData(), schema=SCHEMA, autoload_with=connexion)
    lignes = preparer_lignes(df, id_import)
    if lignes:
        connexion.execute(insert(table), lignes)
    return len(lignes)


def identifiant_utilisateur(connexion: Connection, nom_utilisateur: str) -> int:
    table = Table("utilisateur", MetaData(), schema=SCHEMA, autoload_with=connexion)
    requete = select(table.c.id_utilisateur).where(table.c.nom_utilisateur == nom_utilisateur)
    # int() : Oracle renvoie l'identifiant sous forme de nombre à virgule (1.0)
    return int(connexion.execute(requete).scalar_one())
