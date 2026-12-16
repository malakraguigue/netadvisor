"""Essai manuel du chargement dans Oracle (à lancer depuis le dossier backend) :

    python scripts/essai_chargement.py

Attention : les imports 1 à 4 sont validés (COMMIT) et restent dans la base, comme un vrai import.
L'essai de performance (50 000 lignes) est annulé à la fin (rollback).
"""
import os
import sys
import tempfile
import time
from pathlib import Path

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.etl.chargement import fusionner_staging, sites_des_cellules
from app.etl.lecture import COLONNES_OBLIGATOIRES, lire_csv
from app.etl.pipeline import executer_etl, transformer
from app.etl.staging import charger_staging, creer_import, creer_moteur, identifiant_utilisateur


def charger_env(chemin: Path) -> None:
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if "=" in ligne and not ligne.startswith("#"):
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip())


def compter(moteur) -> dict:
    with moteur.connect() as connexion:
        return {
            table: connexion.execute(text(f"SELECT COUNT(*) FROM netadvisor_owner.{table}")).scalar_one()
            for table in ("mesure_kpi", "cellule", "site", "region", "stg_kpi")
        }


def importer(moteur, chemin: Path, id_utilisateur: int) -> dict:
    with moteur.begin() as connexion:
        id_import = creer_import(connexion, chemin.name, id_utilisateur)
    return executer_etl(moteur, id_import, chemin)


def verifier(intitule: str, condition: bool) -> None:
    print(f"  [{'OK' if condition else 'ÉCHEC'}] {intitule}")


racine = Path(__file__).resolve().parents[2]
charger_env(racine / ".env")
moteur = creer_moteur()
with moteur.connect() as connexion:
    id_utilisateur = identifiant_utilisateur(connexion, "admin")
echantillon = racine / "data" / "echantillon_kpi.csv"
dossier = Path(tempfile.mkdtemp())
entete = ";".join(COLONNES_OBLIGATOIRES)

print("1. Import du fichier d'exemple")
avant = compter(moteur)
rapport = importer(moteur, echantillon, id_utilisateur)
apres = compter(moteur)
print("  ", rapport)
verifier("statut PARTIEL (3 lignes rejetées)", rapport["statut"] == "PARTIEL")
with moteur.connect() as connexion:
    nb_mesures_import = connexion.execute(
        text("SELECT COUNT(*) FROM netadvisor_owner.mesure_kpi WHERE id_import = :i"), {"i": rapport["id_import"]}
    ).scalar_one()
verifier("les 30 lignes propres sont en base pour cet import", nb_mesures_import == 30)
verifier("staging vidé", apres["stg_kpi"] == 0)

print("2. Même fichier importé une deuxième fois")
avant = apres
rapport = importer(moteur, echantillon, id_utilisateur)
apres = compter(moteur)
print("  ", rapport)
verifier("statut PARTIEL", rapport["statut"] == "PARTIEL")
verifier("aucune mesure en double (nombre inchangé)", apres == avant)

print("3. Fichier qui provoque une erreur Oracle (trafic trop grand pour NUMBER(14,3))")
fichier_erreur = dossier / "erreur.csv"
fichier_erreur.write_text(
    entete + "\n"
    "2026-12-03 08:00;C900;S900;Région d'essai;10;1;20;30;99\n"
    "2026-12-03 08:00;C901;S900;Région d'essai;100000000000000;1;20;30;99\n",
    encoding="utf-8",
)
avant = apres
rapport = importer(moteur, fichier_erreur, id_utilisateur)
apres = compter(moteur)
print("  ", rapport)
verifier("statut ECHEC avec un message", rapport["statut"] == "ECHEC" and rapport["message_erreur"])
verifier("base revenue à l'état précédent (mesures, cellules, sites, régions, staging)", apres == avant)

print("4. Fichier au mauvais format")
fichier_refuse = dossier / "refuse.csv"
fichier_refuse.write_text("date_mesure;code_cellule\n2026-12-03 08:00;C001\n", encoding="utf-8")
rapport = importer(moteur, fichier_refuse, id_utilisateur)
print("  ", rapport)
verifier("statut REFUSE", rapport["statut"] == "REFUSE")
verifier("rien n'est chargé", compter(moteur) == apres)

print("5. Performance : 50 000 lignes (annulé à la fin)")
fichier_gros = dossier / "gros.csv"
lignes = [
    f"2026-12-{1 + i // 5000:02d} {(i // 500) % 10 + 8:02d}:00;P{i % 500:04d};PS{i % 50:03d};Région perf;"
    "50;1.5;30;40;99"
    for i in range(50_000)
]
fichier_gros.write_text(entete + "\n" + "\n".join(lignes) + "\n", encoding="utf-8")
debut = time.perf_counter()
with moteur.connect() as connexion:
    id_import = creer_import(connexion, fichier_gros.name, id_utilisateur)
    df, _ = lire_csv(fichier_gros)
    propres, rejets, _ = transformer(df, sites_des_cellules(connexion))
    charger_staging(connexion, id_import, propres)
    fusionner_staging(connexion, id_import)
    nb = connexion.execute(
        text("SELECT COUNT(*) FROM netadvisor_owner.mesure_kpi WHERE id_import = :i"), {"i": id_import}
    ).scalar_one()
    duree = time.perf_counter() - debut
    connexion.rollback()
print(f"   {nb} mesures fusionnées en {duree:.1f} s (lecture, nettoyage, staging et MERGE)")
verifier("50 000 lignes en moins d'une minute", nb == 50_000 and duree < 60)
