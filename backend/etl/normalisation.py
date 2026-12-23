"""US-13 : Uniformiser les formats (dates, unités, taux).

Entrée  : le DataFrame produit par US-11 (Extract). Les valeurs peuvent être
          du texte (lecture avec dtype=str) ou déjà des nombres.
Sortie  : une copie normalisée. L'entrée n'est jamais modifiée.

Règles appliquées (document Règles de gestion) :
- RG-ETL-06 : dates JJ/MM/AAAA et AAAA-MM-JJ, avec ou sans heure,
              converties en datetime.
- RG-ETL-07 : unités de référence : débit en Mbit/s, latence en ms,
              trafic en Go, taux en pourcentage.
- RG-ETL-08 : une valeur impossible à convertir est marquée invalide
              pour US-14, qui décide du rejet de la ligne.

Hors périmètre de US-13 :
- les valeurs vides (US-12 : valeurs manquantes) ne sont pas marquées invalides ;
- les plages (taux entre 0 et 100, valeurs négatives, date future) sont
  contrôlées par US-14.
"""
from __future__ import annotations

import re

import pandas as pd

COLONNE_DATE = "date"

# Formats de date acceptés (RG-ETL-06). Le jour vient toujours avant le mois.
FORMATS_DATE = (
    "%d/%m/%Y",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %H:%M:%S",
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
)

# Facteur de conversion vers l'unité de référence (RG-ETL-07).
# Une valeur sans unité est déjà supposée dans l'unité de référence.
UNITES_TAUX = {"": 1.0, "%": 1.0}
UNITES_DEBIT = {  # référence : Mbit/s
    "": 1.0,
    "mbit/s": 1.0,
    "mbps": 1.0,
    "kbit/s": 1 / 1000,
    "kbps": 1 / 1000,
    "gbit/s": 1000.0,
    "gbps": 1000.0,
}
UNITES_LATENCE = {"": 1.0, "ms": 1.0, "s": 1000.0}  # référence : ms
UNITES_TRAFIC = {"": 1.0, "go": 1.0, "mo": 1 / 1024, "to": 1024.0}  # référence : Go

COLONNES_NUMERIQUES = {
    "trafic": UNITES_TRAFIC,
    "taux_coupure": UNITES_TAUX,
    "debit": UNITES_DEBIT,
    "latence": UNITES_LATENCE,
    "disponibilite": UNITES_TAUX,
}
COLONNES_ATTENDUES = (COLONNE_DATE, *COLONNES_NUMERIQUES)

MOTIF_DATE_INVALIDE = "DATE_INVALIDE"
MOTIF_VALEUR_INVALIDE = "VALEUR_INVALIDE"

# Un nombre (virgule ou point décimal) suivi d'une unité facultative.
_NOMBRE_UNITE = re.compile(r"^([+-]?\d+(?:[.,]\d+)?)\s*([a-zµ/%]*)$")
_VALEURS_VIDES = ("", "nan", "none", "null", "n/a", "na")


def _vers_texte(serie: pd.Series) -> pd.Series:
    """Texte nettoyé ; les valeurs vides deviennent <NA>."""
    texte = (
        serie.astype("string")
        .str.replace("\u00a0", " ", regex=False)
        .str.strip()
    )
    return texte.mask(texte.str.lower().isin(_VALEURS_VIDES))


def _convertir_date(serie: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Renvoie (dates converties, masque des valeurs invalides)."""
    brut = _vers_texte(serie)
    resultat = pd.Series(pd.NaT, index=brut.index, dtype="datetime64[ns]")
    for format_date in FORMATS_DATE:
        essai = pd.to_datetime(brut, format=format_date, errors="coerce")
        resultat = resultat.fillna(essai)
    invalide = brut.notna() & resultat.isna()
    return resultat, invalide


def _convertir_numerique(
    serie: pd.Series, unites: dict[str, float]
) -> tuple[pd.Series, pd.Series]:
    """Renvoie (valeurs dans l'unité de référence, masque des valeurs invalides)."""
    brut = _vers_texte(serie)
    extrait = brut.str.lower().str.extract(_NOMBRE_UNITE)
    nombre = pd.to_numeric(
        extrait[0].str.replace(",", ".", regex=False), errors="coerce"
    ).astype("float64")
    facteur = pd.to_numeric(extrait[1].map(unites), errors="coerce").astype("float64")
    valeur = nombre * facteur  # NaN si le nombre ou l'unité est inconnu
    invalide = brut.notna() & valeur.isna()
    return valeur, invalide


def uniformiser_formats(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise dates, unités et taux d'un DataFrame de KPI réseau.

    Colonnes ajoutées pour US-14 :
    - ``invalide`` (bool) : au moins une valeur n'a pas pu être convertie ;
    - ``motif_rejet`` (str) : DATE_INVALIDE et/ou VALEUR_INVALIDE, "" sinon ;
    - ``colonnes_invalides`` (str) : noms des colonnes en cause, séparés par ";".

    La valeur impossible à convertir devient NaN (ou NaT pour une date).
    L'index d'origine est conservé, ce qui permet de retrouver la ligne du
    fichier source dans le rapport de qualité.

    Lève ValueError si une colonne attendue manque (US-07 doit l'avoir bloqué).
    """
    manquantes = [c for c in COLONNES_ATTENDUES if c not in df.columns]
    if manquantes:
        raise ValueError(f"Colonnes manquantes : {', '.join(manquantes)}")

    resultat = df.copy()
    invalides: dict[str, pd.Series] = {}

    resultat[COLONNE_DATE], invalides[COLONNE_DATE] = _convertir_date(df[COLONNE_DATE])
    for colonne, unites in COLONNES_NUMERIQUES.items():
        resultat[colonne], invalides[colonne] = _convertir_numerique(df[colonne], unites)

    masques = pd.DataFrame(invalides)
    date_invalide = masques[COLONNE_DATE]
    valeur_invalide = masques.drop(columns=COLONNE_DATE).any(axis=1)

    motif = pd.Series("", index=df.index, dtype="object")
    motif[date_invalide] = MOTIF_DATE_INVALIDE
    motif[valeur_invalide & ~date_invalide] = MOTIF_VALEUR_INVALIDE
    motif[valeur_invalide & date_invalide] = f"{MOTIF_DATE_INVALIDE};{MOTIF_VALEUR_INVALIDE}"

    colonnes = pd.Series("", index=df.index, dtype="object")
    for nom, masque in masques.items():
        colonnes[masque] = colonnes[masque].map(lambda x, n=nom: n if x == "" else f"{x};{n}")

    resultat["invalide"] = masques.any(axis=1)
    resultat["motif_rejet"] = motif
    resultat["colonnes_invalides"] = colonnes
    return resultat
