"""Enchaînement de l'ETL pour un import déjà créé par l'API (statut EN_COURS).

1. EXTRACT : lecture du CSV. Format invalide : statut REFUSE, rien n'est chargé.
2. TRANSFORM : conversion des formats, lignes invalides, doublons, valeurs manquantes.
3. Rejets enregistrés dans REJET_LIGNE, dans une transaction à part (gardés même si la suite échoue).
   Plus de 50 % de lignes rejetées : statut ECHEC, rien n'est chargé (RG-IMP-06).
4. Une seule transaction : STG_KPI, fusion dans MESURE_KPI, statut REUSSI ou PARTIEL, puis COMMIT.
5. Erreur pendant le chargement : ROLLBACK de toute l'étape 4, puis statut ECHEC avec un message.
"""
from collections.abc import Callable
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine

from app.etl.chargement import (
    TAILLE_COLONNES_IGNOREES,
    TAILLE_MESSAGE,
    enregistrer_rejets,
    fusionner_staging,
    message_echec,
    mettre_a_jour_import,
    sites_des_cellules,
    statut_final,
)
from app.etl.lecture import FormatFichierInvalide, lire_csv
from app.etl.nettoyage import nettoyer
from app.etl.staging import charger_staging
from app.etl.validation import trop_de_rejets, valider


def transformer(df: pd.DataFrame, sites_connus: dict[str, str]) -> tuple[pd.DataFrame, list[dict], dict]:
    """Étape TRANSFORM complète : renvoie (lignes propres, rejets, compteurs)."""
    valides, rejets_invalides, corrigees = valider(df, sites_connus)
    propres, rejets_cle, rapport = nettoyer(valides)
    rejets = sorted(rejets_invalides + rejets_cle, key=lambda rejet: rejet["numero_ligne"])
    rapport["nb_lignes_rejetees"] = len(rejets)
    rapport["nb_lignes_corrigees"] = int(propres["numero_ligne"].isin(corrigees).sum())
    return propres, rejets, rapport


def executer_etl(
    moteur: Engine,
    id_import: int,
    chemin: str | Path,
    signaler: Callable[[str], None] | None = None,
) -> dict:
    """Traite le fichier de l'import id_import et renvoie le rapport (statut et compteurs).

    signaler (facultatif) reçoit l'étape en cours : "lecture", "nettoyage" puis "chargement",
    pour afficher la progression à l'écran (US-06). Sans ce paramètre, rien ne change.
    """
    signaler = signaler or (lambda etape: None)

    # 1. EXTRACT
    signaler("lecture")
    try:
        df, rapport_lecture = lire_csv(chemin)
    except (FormatFichierInvalide, pd.errors.ParserError) as erreur:
        message = f"Fichier refusé : {erreur}"[:TAILLE_MESSAGE]
        with moteur.begin() as connexion:
            mettre_a_jour_import(connexion, id_import, "REFUSE", message_erreur=message)
        return {"id_import": id_import, "statut": "REFUSE", "message_erreur": message}

    compteurs = {
        "nb_lignes_lues": rapport_lecture["nb_lignes_lues"],
        "colonnes_ignorees": ", ".join(rapport_lecture["colonnes_ignorees"])[:TAILLE_COLONNES_IGNOREES] or None,
    }

    try:
        # 2. TRANSFORM
        signaler("nettoyage")
        with moteur.connect() as connexion:
            sites_connus = sites_des_cellules(connexion)
        propres, rejets, rapport_transformation = transformer(df, sites_connus)
        compteurs.update(rapport_transformation)

        # 3. Rejets : transaction à part, validée tout de suite
        signaler("chargement")
        with moteur.begin() as connexion:
            enregistrer_rejets(connexion, id_import, rejets)

        if trop_de_rejets(compteurs["nb_lignes_rejetees"], compteurs["nb_lignes_lues"]):
            message = (
                f"Import échoué : {compteurs['nb_lignes_rejetees']} lignes rejetées sur "
                f"{compteurs['nb_lignes_lues']}, soit plus de 50 %. Aucune mesure de ce fichier n'a été "
                "enregistrée et les données déjà présentes sont inchangées."
            )
            with moteur.begin() as connexion:
                mettre_a_jour_import(
                    connexion, id_import, "ECHEC", nb_lignes_chargees=0, message_erreur=message, **compteurs
                )
            return {
                "id_import": id_import, "statut": "ECHEC", "nb_lignes_chargees": 0,
                "message_erreur": message, **compteurs,
            }

        # 4. Chargement : une seule transaction (COMMIT à la fin, ROLLBACK si une erreur survient)
        statut = statut_final(compteurs["nb_lignes_rejetees"])
        with moteur.begin() as connexion:
            nb_lignes_chargees = charger_staging(connexion, id_import, propres)
            fusionner_staging(connexion, id_import)
            mettre_a_jour_import(
                connexion, id_import, statut, nb_lignes_chargees=nb_lignes_chargees, **compteurs
            )
    except Exception as erreur:
        # 5. Échec : la transaction du chargement a déjà été annulée en sortant du bloc « with »
        message = message_echec(erreur)
        with moteur.begin() as connexion:
            mettre_a_jour_import(
                connexion, id_import, "ECHEC", nb_lignes_chargees=0, message_erreur=message, **compteurs
            )
        return {"id_import": id_import, "statut": "ECHEC", "message_erreur": message, **compteurs}

    return {"id_import": id_import, "statut": statut, "nb_lignes_chargees": nb_lignes_chargees, **compteurs}
