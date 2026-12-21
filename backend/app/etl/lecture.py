"""ETL, étape EXTRACT : lecture du fichier CSV importé."""
import io
import unicodedata
from pathlib import Path

import pandas as pd

# Colonnes attendues, reconnues par leur nom (l'ordre dans le fichier n'a pas d'importance)
COLONNES_OBLIGATOIRES = [
    "date_mesure",
    "code_cellule",
    "code_site",
    "nom_region",
    "trafic_go",
    "taux_coupure_pct",
    "debit_mbps",
    "latence_ms",
    "disponibilite_pct",
]

# Noms de l'en-tête officiel (RG-IMP-02) -> noms utilisés par l'ETL et la base.
# Les deux écritures sont acceptées dans un fichier.
NOMS_FICHIER = {
    "date": "date_mesure",
    "cellule": "code_cellule",
    "site": "code_site",
    "region": "nom_region",
    "trafic": "trafic_go",
    "taux_coupure": "taux_coupure_pct",
    "debit": "debit_mbps",
    "latence": "latence_ms",
    "disponibilite": "disponibilite_pct",
}


# Nom officiel de chaque colonne, pour les messages (l'utilisateur connaît l'en-tête du fichier)
NOMS_OFFICIELS = {interne: officiel for officiel, interne in NOMS_FICHIER.items()}

# Encodages acceptés, dans l'ordre d'essai : UTF-8 (avec ou sans BOM), puis Windows-1252,
# le « Latin-1 » d'Excel sous Windows (RG-IMP-01 : Latin-1 toléré).
ENCODAGES = {"utf-8-sig": "UTF-8", "cp1252": "Windows-1252"}

# Séparateurs reconnus pour expliquer un refus : seul le point-virgule est accepté (RG-IMP-01)
AUTRES_SEPARATEURS = {",": "la virgule (,)", "\t": "la tabulation", "|": "la barre verticale (|)"}

FORMAT_ATTENDU = (
    "Format attendu : fichier CSV encodé en UTF-8, séparateur point-virgule (;), "
    "en-tête " + ";".join(NOMS_FICHIER) + "."
)


class FormatFichierInvalide(Exception):
    """Le fichier ne peut pas être lu comme un CSV de mesures (import refusé)."""


def normaliser_nom(nom: str) -> str:
    """Nom de colonne comparable : sans accents, en minuscules, espaces et tirets remplacés par _.

    « Région », « REGION » et « region » donnent tous « region » (RG-IMP-02 : casse et accents tolérés).
    """
    sans_accents = "".join(
        car for car in unicodedata.normalize("NFKD", str(nom)) if not unicodedata.combining(car)
    )
    return "_".join(sans_accents.strip().lower().replace("-", " ").split())


def decoder(contenu: bytes) -> tuple[str, str]:
    """(texte, nom de l'encodage) : UTF-8, sinon Windows-1252. Un fichier binaire est refusé."""
    if b"\x00" in contenu:
        raise FormatFichierInvalide(
            "Format non reconnu : le fichier n'est pas un fichier texte CSV. " + FORMAT_ATTENDU
        )
    for encodage, nom in ENCODAGES.items():
        try:
            return contenu.decode(encodage), nom
        except UnicodeDecodeError:
            continue
    raise FormatFichierInvalide("Encodage non reconnu. " + FORMAT_ATTENDU)


def verifier_entete(texte: str) -> None:
    """Contrôles faits avant la lecture : fichier vide, faux CSV, mauvais séparateur (US-07)."""
    if not texte.strip():
        raise FormatFichierInvalide("Le fichier est vide.")
    debut = texte.lstrip()[0]
    if debut in "{[<":
        nature = "du JSON" if debut in "{[" else "du HTML ou du XML"
        raise FormatFichierInvalide(
            f"Format non reconnu : le contenu ressemble à {nature}, pas à un fichier CSV. " + FORMAT_ATTENDU
        )
    entete = texte.lstrip().splitlines()[0]
    if ";" not in entete:
        for separateur, nom in AUTRES_SEPARATEURS.items():
            if separateur in entete:
                raise FormatFichierInvalide(
                    f"Séparateur non reconnu : le fichier utilise {nom}, le séparateur attendu est "
                    "le point-virgule (;). " + FORMAT_ATTENDU
                )
        raise FormatFichierInvalide(
            "Format non reconnu : la première ligne n'est pas un en-tête de colonnes séparées par "
            "des points-virgules. " + FORMAT_ATTENDU
        )


def lire_csv(chemin: str | Path) -> tuple[pd.DataFrame, dict]:
    """Lit un CSV (séparateur point-virgule, UTF-8 ou Windows-1252) et renvoie (DataFrame, rapport).

    - Le format est contrôlé d'abord (US-07) : fichier vide, faux CSV, séparateur, colonnes, aucune
      ligne de données. Un problème lève FormatFichierInvalide avec un message pour l'utilisateur.
    - Toutes les colonnes sont lues en texte : le nettoyage et la conversion viennent après.
    - Les colonnes sont reconnues par leur nom (casse et accents tolérés) ; une colonne en plus est
      ignorée et signalée.
    - La colonne numero_ligne donne la ligne d'origine dans le fichier (l'en-tête est la ligne 1).
    - Le rapport contient nb_lignes_lues, colonnes_ignorees et encodage.
    """
    contenu = Path(chemin).read_bytes()
    texte, encodage = decoder(contenu)
    verifier_entete(texte)

    # Seule une case vide est manquante : « N/A » doit rester un texte, rejeté ensuite (RG-ETL-08)
    df = pd.read_csv(io.StringIO(texte), sep=";", dtype=str, keep_default_na=False, na_values=[""])

    df.columns = [normaliser_nom(nom) for nom in df.columns]

    df = df.rename(columns={
        officiel: interne for officiel, interne in NOMS_FICHIER.items() if interne not in df.columns
    })

    absentes = [nom for nom in COLONNES_OBLIGATOIRES if nom not in df.columns]
    if absentes:
        noms = ", ".join(NOMS_OFFICIELS[nom] for nom in absentes)
        pluriel = "s" if len(absentes) > 1 else ""
        raise FormatFichierInvalide(f"Colonne{pluriel} manquante{pluriel} : {noms}. " + FORMAT_ATTENDU)

    if df.empty:
        raise FormatFichierInvalide("Le fichier ne contient aucune ligne de données (seulement l'en-tête).")

    colonnes_ignorees = [nom for nom in df.columns if nom not in COLONNES_OBLIGATOIRES]
    df = df[COLONNES_OBLIGATOIRES].copy()
    df.insert(0, "numero_ligne", range(2, len(df) + 2))

    return df, {"nb_lignes_lues": len(df), "colonnes_ignorees": colonnes_ignorees, "encodage": encodage}
