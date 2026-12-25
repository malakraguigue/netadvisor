"""Essai manuel des KPI du tableau de bord sur Oracle (à lancer depuis le dossier backend) :

    python scripts/essai_kpi.py

À lancer sur une base qui vient d'être recréée (docker compose down -v, puis 00_init.sh).
Importe le scénario 15, compare les moyennes par région de l'API aux résultats attendus,
puis importe le scénario 16 (50 000 lignes) et chronomètre le tableau de bord.
Les imports sont validés (COMMIT) et restent dans la base, comme de vrais imports.
"""
import csv
from datetime import datetime
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("JWT_SECRET", "secret-de-l-essai-0123456789abcdef0123456789")

from fastapi.testclient import TestClient  # noqa: E402

from app.auth.jetons import creer_jeton  # noqa: E402
from app.etl.pipeline import executer_etl  # noqa: E402
from app.etl.staging import creer_import, creer_moteur, identifiant_utilisateur  # noqa: E402
from app.main import app  # noqa: E402


def charger_env(chemin: Path) -> None:
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if "=" in ligne and not ligne.startswith("#"):
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip())


def verifier(intitule: str, condition: bool) -> None:
    print(f"  [{'OK' if condition else 'ÉCHEC'}] {intitule}")


racine = Path(__file__).resolve().parents[2]
charger_env(racine / ".env")
scenarios = racine / "data" / "NetAdvisor_scenarios_test"
moteur = creer_moteur()
with moteur.connect() as connexion:
    id_utilisateur = identifiant_utilisateur(connexion, "admin")


def importer(nom: str) -> dict:
    with moteur.begin() as connexion:
        id_import = creer_import(connexion, nom, id_utilisateur)
    return executer_etl(moteur, id_import, scenarios / nom)


client = TestClient(app)
entetes = {"Authorization": f"Bearer {creer_jeton(id_utilisateur, 'admin', 'ANALYSTE')}"}


def get(chemin: str):
    reponse = client.get(chemin, headers=entetes)
    reponse.raise_for_status()
    return reponse.json()


print("1. Base vide")
resume = get("/kpi/resume")
verifier("base_vide = true et aucune mesure", resume["base_vide"] and resume["nb_mesures"] == 0)

print("2. Scénario 15 : moyennes par région")
rapport = importer("15_dashboard_multi_regions.csv")
print("  ", rapport["statut"], rapport.get("nb_lignes_chargees"), "lignes chargées")
# Le fichier contient deux tableaux séparés par une ligne vide : moyennes par région, puis
# classement des cellules. Seul le premier est lu ici.
texte = (scenarios / "15_dashboard_resultats_attendus.csv").read_text(encoding="utf-8")
premier_tableau = texte.strip().split("\n\n")[0].splitlines()
attendu = {ligne["region"]: ligne for ligne in csv.DictReader(premier_tableau, delimiter=";")}
regions = {ligne["region"]: ligne for ligne in get("/kpi/par-region")}
correspondance = {
    "nb_lignes": "nb_mesures", "trafic_total": "trafic_total",
    "taux_coupure_moyen": "taux_coupure_moyen", "debit_moyen": "debit_moyen",
    "latence_moyenne": "latence_moyenne", "disponibilite_moyenne": "disponibilite_moyenne",
}
ecarts = [
    (region, colonne, valeurs[colonne], regions.get(region, {}).get(cle))
    for region, valeurs in attendu.items()
    for colonne, cle in correspondance.items()
    if regions.get(region, {}).get(cle) is None
    or abs(float(valeurs[colonne]) - float(regions[region][cle])) > 0.01
]
for ecart in ecarts:
    print("   écart :", ecart)
verifier(f"{len(attendu)} régions identiques aux résultats attendus (à 0,01 près)",
         len(attendu) == 6 and not ecarts)
resume = get("/kpi/resume")
verifier("1 080 mesures, base_vide = false", resume["nb_mesures"] == 1080 and not resume["base_vide"])

print("3. Filtres")
arbre = get("/kpi/filtres")
cellules = [c for r in arbre for s in r["sites"] for c in s["cellules"]]
cellules_tanger = [c for r in arbre if r["region"] == "Tanger" for s in r["sites"] for c in s["cellules"]]
verifier("listes des filtres : 6 régions, 36 cellules dont 6 à Tanger",
         sorted(r["region"] for r in arbre) == sorted(attendu)
         and len(cellules) == len(set(cellules)) == 36 and len(cellules_tanger) == 6)
tanger = get("/kpi/resume?region=Tanger")
semaine = get("/kpi/resume?debut=2026-11-01&fin=2026-11-07")
cellule = get("/kpi/resume?region=Tanger&cellule=CELL_001&debut=2026-11-01&fin=2026-11-01")
verifier("région : 180 mesures (6 cellules x 30 jours)", tanger["nb_mesures"] == 180)
verifier("période du 1er au 7 inclus : 252 mesures (36 cellules x 7 jours)",
         semaine["nb_mesures"] == 252)
verifier("cellule et jour : 1 mesure", cellule["nb_mesures"] == 1)
inconnue = get("/kpi/resume?region=Inconnue")
verifier("filtre sans résultat : 0 mesure mais base_vide = false",
         inconnue["nb_mesures"] == 0 and not inconnue["base_vide"])
reponse = client.get("/kpi/resume?debut=2026-11-30&fin=2026-11-01", headers=entetes)
verifier("période inversée refusée (422) avec un message",
         reponse.status_code == 422 and "Période invalide" in reponse.json()["detail"])

print("4. Courbes d'évolution")
mois = get("/kpi/evolution")
verifier("sans période : 30 points journaliers de 36 mesures",
         mois["granularite"] == "jour" and len(mois["points"]) == 30
         and all(p["nb_mesures"] == 36 for p in mois["points"]))
verifier("somme du trafic des points = trafic total du résumé (à l'arrondi près)",
         abs(sum(p["trafic_total"] for p in mois["points"]) - resume["trafic_total"]) < 0.01 * 30)
# RG-DSH-02 : 3 jours ou moins donne horaire seulement si les données sont horaires.
jour = get("/kpi/evolution?region=Tanger&debut=2026-11-05&fin=2026-11-05")
verifier("un jour de données journalières : on reste en journalier (1 point, 6 mesures de Tanger)",
         jour["granularite"] == "jour" and len(jour["points"]) == 1
         and jour["points"][0]["nb_mesures"] == 6)
quatre = get("/kpi/evolution?debut=2026-11-01&fin=2026-11-04")
verifier("4 jours : journalier, 4 points", quatre["granularite"] == "jour" and len(quatre["points"]) == 4)

print("5. Performance avec 50 000 lignes de plus (scénario 16)")
# Le scénario 16 est prévu pour une base vide : après le 15, ses cellules CELL_007 à CELL_036
# sont déclarées sur d'autres sites, donc 3 000 lignes sont rejetées (SITE_INCOHERENT, RG-ETL-09).
rapport = importer("16_performance_50000_lignes.csv")
print("  ", rapport["statut"], rapport.get("nb_lignes_chargees"), "lignes chargées")
durees = []
for chemin in ("/kpi/resume", "/kpi/par-region", "/kpi/filtres", "/kpi/evolution", "/kpi/resume?region=Tanger&debut=2026-09-01"):
    debut = time.perf_counter()
    get(chemin)
    durees.append(time.perf_counter() - debut)
print("   " + ", ".join(f"{d:.2f} s" for d in durees))
verifier("chaque appel du tableau de bord en moins de 3 s", max(durees) < 3)

print("6. Granularité hebdomadaire et horaire (RG-DSH-02)")
total = get("/kpi/resume")["nb_mesures"]
semaines = get("/kpi/evolution")  # du 1er août au 30 novembre : plus de 90 jours
verifier("plus de 90 jours : hebdomadaire, chaque point un lundi, toutes les mesures comptées",
         semaines["granularite"] == "semaine"
         and all(datetime.fromisoformat(p["instant"]).weekday() == 0 for p in semaines["points"])
         and sum(p["nb_mesures"] for p in semaines["points"]) == total)
rapport = importer("18_etl_dates_et_cles.csv")  # seul scénario avec des heures
print("  ", rapport["statut"], rapport.get("nb_lignes_chargees"), "lignes chargées")
heures = get("/kpi/evolution?cellule=CELL_001&debut=2026-11-01&fin=2026-11-01")
verifier("1 jour de données horaires : horaire, points à 0 h, 8 h, 14 h et 20 h",
         heures["granularite"] == "heure"
         and [datetime.fromisoformat(p["instant"]).hour for p in heures["points"]] == [0, 8, 14, 20])
trois = get("/kpi/evolution?cellule=CELL_001&debut=2026-11-01&fin=2026-11-03")
verifier("3 jours avec des heures : horaire", trois["granularite"] == "heure")
