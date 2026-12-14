"""Essai manuel : lire le CSV d'exemple et le placer dans STG_KPI (annulé à la fin, rien n'est gardé).

À lancer depuis le dossier backend :  python scripts/essai_staging.py
"""
import os
import sys
from pathlib import Path

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.etl.lecture import lire_csv
from app.etl.staging import charger_staging, creer_import, creer_moteur, identifiant_utilisateur


def charger_env(chemin: Path) -> None:
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if "=" in ligne and not ligne.startswith("#"):
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip())


racine = Path(__file__).resolve().parents[2]
charger_env(racine / ".env")

df, rapport = lire_csv(racine / "data" / "echantillon_kpi.csv")
print("Lignes lues :", rapport["nb_lignes_lues"])

# Provisoire : le nettoyage (SCRUM-30) n'existe pas encore, on écarte à la main les lignes sans clé.
df = df.dropna(subset=["date_mesure", "code_cellule", "code_site"])
print("Lignes avec clés complètes :", len(df))

moteur = creer_moteur()
with moteur.connect() as connexion:
    id_utilisateur = identifiant_utilisateur(connexion, "admin")
    id_import = creer_import(connexion, "echantillon_kpi.csv", id_utilisateur)
    nombre = charger_staging(connexion, id_import, df)
    dans_la_base = connexion.execute(
        text("SELECT COUNT(*) FROM netadvisor_owner.stg_kpi WHERE id_import = :i"), {"i": id_import}
    ).scalar_one()
    print(f"Import {id_import} : {nombre} lignes envoyées, {dans_la_base} lignes dans STG_KPI")
    connexion.rollback()
    print("Essai annulé (rollback) : rien n'est resté dans la base.")
