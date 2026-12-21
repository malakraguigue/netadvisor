"""Mise en forme du fichier CSV exporté (RG-EXP-01, RG-EXP-06).

Format, pour une ouverture correcte dans Excel : séparateur point-virgule, UTF-8 avec BOM,
une ligne d'en-tête, dates ISO (AAAA-MM-JJ, avec l'heure si elle n'est pas minuit), virgule
décimale. L'en-tête reprend celui des fichiers importés : un fichier exporté peut être réimporté.
"""
import csv
import io
from datetime import datetime
from decimal import Decimal

ENTETE = ["date", "cellule", "site", "region", "trafic", "taux_coupure", "debit", "latence", "disponibilite"]
COLONNES = [
    "date_mesure", "code_cellule", "code_site", "nom_region",
    "trafic_go", "taux_coupure_pct", "debit_mbps", "latence_ms", "disponibilite_pct",
]
ENCODAGE = "utf-8-sig"  # UTF-8 avec BOM : Excel reconnaît alors les accents


def formater_date(valeur: datetime) -> str:
    if (valeur.hour, valeur.minute, valeur.second) == (0, 0, 0):
        return valeur.strftime("%Y-%m-%d")
    return valeur.strftime("%Y-%m-%d %H:%M" if valeur.second == 0 else "%Y-%m-%d %H:%M:%S")


def formater_nombre(valeur) -> str:
    """Nombre avec virgule décimale, sans notation scientifique ni zéros inutiles ; vide si NULL."""
    if valeur is None:
        return ""
    texte = format(Decimal(str(valeur)), "f")
    if "." in texte:
        texte = texte.rstrip("0").rstrip(".")
    return texte.replace(".", ",")


def mesures_en_csv(mesures: list[dict]) -> bytes:
    """Contenu du fichier (octets, BOM compris)."""
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";", lineterminator="\r\n")
    ecrivain.writerow(ENTETE)
    for mesure in mesures:
        ecrivain.writerow([
            formater_date(mesure["date_mesure"]),
            mesure["code_cellule"],
            mesure["code_site"],
            mesure["nom_region"],
            *(formater_nombre(mesure[colonne]) for colonne in COLONNES[4:]),
        ])
    return sortie.getvalue().encode(ENCODAGE)


def nom_du_fichier(maintenant: datetime, type_export: str = "donnees") -> str:
    """netadvisor_<type>_<AAAAMMJJ-HHMM>.csv (RG-EXP-06)."""
    return f"netadvisor_{type_export}_{maintenant:%Y%m%d-%H%M}.csv"
