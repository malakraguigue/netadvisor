"""Rapport de qualité d'un import (US-16) : compteurs enregistrés par l'ETL, contrôle et export CSV.

Contrôle : lignes lues = lignes chargées + lignes rejetées + doublons supprimés.
Il s'applique aux imports terminés (REUSSI, PARTIEL) et aux imports refusés (0 ligne lue).
Pour un import en ECHEC, aucune ligne n'est chargée (ROLLBACK) : la différence est affichée
comme « lignes non chargées à cause de l'échec ».
"""
import csv
import io

STATUTS_CONTROLES = ("REUSSI", "PARTIEL", "REFUSE")

LIBELLES_STATUT = {
    "EN_COURS": "En cours",
    "REUSSI": "Réussi",
    "PARTIEL": "Partiel (lignes rejetées)",
    "REFUSE": "Refusé (format invalide)",
    "ECHEC": "Échec du chargement",
}

# (clé du rapport, libellé) dans l'ordre d'affichage et d'export
COMPTEURS = [
    ("nb_lignes_lues", "Lignes lues"),
    ("nb_lignes_chargees", "Lignes chargées"),
    ("nb_lignes_rejetees", "Lignes rejetées"),
    ("nb_lignes_corrigees", "Lignes corrigées"),
    ("nb_doublons", "Doublons supprimés"),
    ("nb_valeurs_manquantes", "Valeurs manquantes traitées"),
]


def construire_rapport(import_fichier: dict) -> dict:
    """Ajoute à la ligne de IMPORT_FICHIER le contrôle de cohérence des compteurs."""
    rapport = dict(import_fichier)
    lues = rapport["nb_lignes_lues"]
    total = rapport["nb_lignes_chargees"] + rapport["nb_lignes_rejetees"] + rapport["nb_doublons"]
    applicable = rapport["statut"] in STATUTS_CONTROLES
    rapport["libelle_statut"] = LIBELLES_STATUT.get(rapport["statut"], rapport["statut"])
    rapport["controle"] = {
        "applicable": applicable,
        "lignes_lues": lues,
        "chargees_rejetees_doublons": total,
        "coherent": (lues == total) if applicable else None,
        "nb_lignes_non_chargees": max(lues - total, 0),
    }
    return rapport


def rapport_en_csv(rapport: dict) -> str:
    """Rapport au format CSV (séparateur « ; », comme les fichiers importés), ouvrable dans Excel."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\r\n")
    ecrivain.writerow(["Rubrique", "Valeur"])
    ecrivain.writerow(["Import n°", rapport["id_import"]])
    ecrivain.writerow(["Fichier", rapport["nom_fichier"]])
    ecrivain.writerow(["Date de l'import", rapport["date_import"].strftime("%d/%m/%Y %H:%M")])
    ecrivain.writerow(["Importé par", rapport["importe_par"]])
    ecrivain.writerow(["Statut", rapport["libelle_statut"]])
    for cle, libelle in COMPTEURS:
        ecrivain.writerow([libelle, rapport[cle]])
    controle = rapport["controle"]
    if controle["applicable"]:
        verdict = "OK" if controle["coherent"] else "INCOHÉRENT"
        ecrivain.writerow([
            "Contrôle : lues = chargées + rejetées + doublons",
            f"{controle['lignes_lues']} = {controle['chargees_rejetees_doublons']} ({verdict})",
        ])
    elif controle["nb_lignes_non_chargees"]:
        ecrivain.writerow(["Lignes non chargées à cause de l'échec", controle["nb_lignes_non_chargees"]])
    ecrivain.writerow(["Colonnes ignorées", rapport.get("colonnes_ignorees") or ""])
    ecrivain.writerow(["Message", rapport.get("message_erreur") or ""])
    # BOM UTF-8 : Excel affiche alors correctement les accents
    return "﻿" + sortie.getvalue()
