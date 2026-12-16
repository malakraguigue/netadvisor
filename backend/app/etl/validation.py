"""ETL, étape TRANSFORM : conversion des formats et rejet des lignes invalides (US-14 / SCRUM-35).

Entrée : le DataFrame renvoyé par lire_csv (toutes les valeurs en texte, colonne numero_ligne).
Sortie : (lignes valides, rejets, numéros des lignes corrigées). L'entrée n'est jamais modifiée.

Un seul motif par ligne, le premier rencontré dans cet ordre :
- DATE_INVALIDE : format non accepté, date impossible ou date future (RG-ETL-06) ;
- VALEUR_INVALIDE : texte dans un nombre, ou valeur hors des bornes (RG-ETL-08) ;
- TROP_DE_VIDES : plus de 2 indicateurs vides sur 5 (RG-ETL-05) ;
- SITE_INCOHERENT : cellule déclarée sur un autre site que le sien (RG-ETL-09).

Les lignes sans date, cellule, site ou région traversent cette étape sans contrôle : c'est
nettoyer() qui les rejette ensuite (MANQUANT_CLE), avant de supprimer les doublons.
"""
from datetime import date

import pandas as pd

from app.etl.lecture import COLONNES_OBLIGATOIRES, NOMS_FICHIER
from app.etl.nettoyage import CHAMPS_OBLIGATOIRES, INDICATEURS, creer_rejets, texte_nettoye
from etl.normalisation import uniformiser_formats

# Bornes incluses, dans l'unité de référence (RG-ETL-08) : (minimum, maximum, unité)
BORNES = {
    "trafic_go": (0, None, "Go"),
    "taux_coupure_pct": (0, 100, "%"),
    "debit_mbps": (0, 10_000, "Mbit/s"),
    "latence_ms": (0, 5_000, "ms"),
    "disponibilite_pct": (0, 100, "%"),
}
NB_VIDES_MAX = 2

# Au-delà de cette part de lignes rejetées, rien n'est chargé (RG-IMP-06)
PART_REJETS_MAX = 0.5

FORMAT_DATE_ISO = "%Y-%m-%d %H:%M:%S"
NOM_COURT = {interne: officiel for officiel, interne in NOMS_FICHIER.items()}


def trop_de_rejets(nb_lignes_rejetees: int, nb_lignes_lues: int) -> bool:
    """Vrai si plus de 50 % des lignes lues sont rejetées (50 % exactement reste accepté)."""
    return nb_lignes_rejetees > nb_lignes_lues * PART_REJETS_MAX


def _convertir(lignes: pd.DataFrame) -> pd.DataFrame:
    """Dates et unités converties par US-13, avec les noms de colonnes de l'ETL."""
    converties = uniformiser_formats(lignes.rename(columns=NOM_COURT))
    return converties.rename(columns=NOMS_FICHIER)


def _sites_incoherents(lignes: pd.DataFrame, sites_connus: dict[str, str]) -> pd.Series:
    """Site attendu pour chaque ligne qui contredit le référentiel, vide pour les autres.

    Pour une cellule encore inconnue, sa première ligne valide dans le fichier fait référence.
    """
    premier_site = lignes.groupby("code_cellule")["code_site"].transform("first")
    attendu = lignes["code_cellule"].map(sites_connus).astype("string").fillna(premier_site)
    return attendu.where(attendu != lignes["code_site"])


def valider(
    df: pd.DataFrame, sites_connus: dict[str, str] | None = None, aujourdhui: date | None = None
) -> tuple[pd.DataFrame, list[dict], set[int]]:
    """Convertit les valeurs et écarte les lignes invalides.

    sites_connus : {code_cellule: code_site} du référentiel en base.
    """
    aujourdhui = aujourdhui or date.today()
    texte = df.copy()
    for nom in COLONNES_OBLIGATOIRES:
        texte[nom] = texte_nettoye(texte[nom])
    texte["code_cellule"] = texte["code_cellule"].str.upper()

    cle_complete = texte[list(CHAMPS_OBLIGATOIRES)].notna().all(axis=1)
    converties = _convertir(texte)
    dates = converties["date_mesure"]
    details = pd.Series(None, index=df.index, dtype="object")

    def noter(masque: pd.Series, motif) -> None:
        """Garde le premier motif trouvé pour chaque ligne dont la clé est complète."""
        for index in df.index[masque & cle_complete & details.isna()]:
            details.at[index] = motif(index)

    # 1. Dates
    noter(dates.isna(), lambda i: f"DATE_INVALIDE : {texte.at[i, 'date_mesure']} (format ou date incorrects)")
    noter(
        dates >= pd.Timestamp(aujourdhui) + pd.Timedelta(days=1),
        lambda i: f"DATE_INVALIDE : {texte.at[i, 'date_mesure']} (date future)",
    )

    # 2. Valeurs : texte non vide mais sans nombre après conversion, puis bornes
    for nom, (minimum, maximum, unite) in BORNES.items():
        valeurs = converties[nom]
        court = NOM_COURT[nom]
        noter(
            texte[nom].notna() & valeurs.isna(),
            lambda i, n=nom, c=court: f"VALEUR_INVALIDE : {c} = {texte.at[i, n]} (valeur non numérique)",
        )
        limites = f"minimum {minimum}" if maximum is None else f"de {minimum} à {maximum}"
        hors_bornes = valeurs < minimum
        if maximum is not None:
            hors_bornes |= valeurs > maximum
        noter(
            hors_bornes,
            lambda i, n=nom, c=court, b=limites, u=unite:
                f"VALEUR_INVALIDE : {c} = {texte.at[i, n]} (attendu : {b} {u})",
        )

    # 3. Indicateurs vides
    vides = texte[INDICATEURS].isna()
    noter(
        vides.sum(axis=1) > NB_VIDES_MAX,
        lambda i: "TROP_DE_VIDES : " + ", ".join(NOM_COURT[n] for n in INDICATEURS if vides.at[i, n]),
    )

    # 4. Site de la cellule, seulement pour les lignes encore valides
    candidates = texte[cle_complete & details.isna()]
    attendu = _sites_incoherents(candidates, sites_connus or {}).reindex(df.index)
    noter(
        attendu.notna(),
        lambda i: f"SITE_INCOHERENT : {texte.at[i, 'code_cellule']} appartient à {attendu.at[i]}, "
                  f"pas à {texte.at[i, 'code_site']}",
    )

    rejets = creer_rejets(df, details.dropna())
    valides = texte[details.isna()].copy()
    convertir = cle_complete[details.isna()]
    valides.loc[convertir, "date_mesure"] = dates[valides.index][convertir].dt.strftime(FORMAT_DATE_ISO)
    for nom in INDICATEURS:
        valides[nom] = converties.loc[valides.index, nom]
    return valides, rejets, _lignes_corrigees(df, texte)


def _lignes_corrigees(df: pd.DataFrame, texte: pd.DataFrame) -> set[int]:
    """Numéros des lignes dont une valeur a été convertie (RG-ETL-06, 07 et 09).

    Date JJ/MM/AAAA, unité, symbole % ou virgule décimale, cellule en minuscules ou avec espaces.
    """
    corrigee = texte["date_mesure"].str.contains("/", regex=False).fillna(False)
    corrigee |= (df["code_cellule"].astype("string") != texte["code_cellule"]).fillna(False)
    for nom in INDICATEURS:
        corrigee |= texte[nom].str.contains(r"[^0-9.+-]", regex=True).fillna(False)
    return set(df.loc[corrigee.astype(bool), "numero_ligne"].astype(int))
