"""ETL, étape TRANSFORM : doublons et valeurs manquantes.

Entrée : le DataFrame renvoyé par lire_csv (toutes les valeurs en texte, colonne numero_ligne).
Sortie : (lignes propres, lignes rejetées, rapport). L'entrée n'est jamais modifiée.

Règles appliquées (critères de la user story) :
- une date, une cellule, un site ou une région absent entraîne le rejet de la ligne,
  avec un motif lisible (enregistré ensuite dans REJET_LIGNE) ;
- deux lignes de même cellule et même date donnent une seule ligne : la dernière du fichier
  est gardée et l'autre est comptée en doublon (RG-ETL-02, RG-ETL-03) ;
- un indicateur vide (trafic, taux de coupure, débit, latence, disponibilité) est gardé vide
  (NULL en base) et compté dans nb_valeurs_manquantes.

Les lignes invalides (dates, bornes, unités) sont écartées avant, par valider() (US-14), qui
signale aussi les lignes corrigées : nb_lignes_corrigees est complété par le pipeline.
"""
import pandas as pd

from app.etl.lecture import COLONNES_OBLIGATOIRES

# Champs sans lesquels une ligne ne peut pas être chargée (non nuls dans STG_KPI).
CHAMPS_OBLIGATOIRES = {
    "date_mesure": "date",
    "code_cellule": "cellule",
    "code_site": "site",
    "nom_region": "région",
}
CLE_DOUBLON = ["code_cellule", "date_mesure"]
INDICATEURS = ["trafic_go", "taux_coupure_pct", "debit_mbps", "latence_ms", "disponibilite_pct"]

# Tailles des colonnes de REJET_LIGNE
TAILLE_CONTENU_BRUT = 2000
TAILLE_MOTIF = 200


def texte_nettoye(serie: pd.Series) -> pd.Series:
    """Enlève les espaces autour des valeurs ; une valeur vide ou faite d'espaces devient manquante."""
    texte = serie.astype("string").str.strip()
    return texte.mask(texte == "")


def _motif(absents: list[str]) -> str:
    noms = ", ".join(CHAMPS_OBLIGATOIRES[nom] for nom in absents)
    return f"MANQUANT_CLE : {noms}"


def creer_rejets(df: pd.DataFrame, motifs: pd.Series) -> list[dict]:
    """Lignes rejetées prêtes pour REJET_LIGNE, avec leur contenu d'origine (motifs : index -> motif)."""
    lignes = df.loc[motifs.index]
    contenus = lignes[COLONNES_OBLIGATOIRES].astype("string").fillna("").to_numpy().tolist()
    return [
        {
            "numero_ligne": int(numero),
            "contenu_brut": ";".join(contenu)[:TAILLE_CONTENU_BRUT],
            "motif": motif[:TAILLE_MOTIF],
        }
        for numero, contenu, motif in zip(lignes["numero_ligne"], contenus, motifs, strict=True)
    ]


def nettoyer(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict], dict]:
    """Applique les règles de rejet, de doublon et de valeurs manquantes.

    Renvoie :
    - les lignes propres (mêmes colonnes que l'entrée, valeurs sans espaces autour) ;
    - les rejets : liste de {numero_ligne, contenu_brut, motif}, prête pour REJET_LIGNE ;
    - le rapport : nb_doublons, nb_valeurs_manquantes, nb_lignes_corrigees, nb_lignes_rejetees.
    """
    lignes = df.copy()
    for nom in COLONNES_OBLIGATOIRES:
        lignes[nom] = texte_nettoye(lignes[nom])

    # 1. Rejet des lignes sans date, cellule, site ou région
    absents = lignes[list(CHAMPS_OBLIGATOIRES)].isna()
    a_rejeter = absents.any(axis=1)

    motifs = pd.Series(
        {
            index: _motif([nom for nom in CHAMPS_OBLIGATOIRES if absents.at[index, nom]])
            for index in lignes.index[a_rejeter]
        },
        dtype="object",
    )
    rejets = creer_rejets(df, motifs)

    # 2. Doublons : même cellule et même date, on garde la dernière ligne du fichier (RG-ETL-02, 03)
    valides = lignes[~a_rejeter]
    est_doublon = valides.duplicated(subset=CLE_DOUBLON, keep="last")
    propres = valides[~est_doublon].reset_index(drop=True)

    # 3. Valeurs manquantes des indicateurs : gardées vides et comptées
    nb_valeurs_manquantes = int(propres[INDICATEURS].isna().sum().sum())

    rapport = {
        "nb_doublons": int(est_doublon.sum()),
        "nb_valeurs_manquantes": nb_valeurs_manquantes,
        "nb_lignes_corrigees": 0,
        "nb_lignes_rejetees": len(rejets),
    }
    return propres, rejets, rapport
