"""
NetAdvisor - Génération des fichiers CSV de scénarios de test.
Chaque fichier teste un scénario précis de l'application (import, ETL,
tableau de bord, anomalies, recommandations, performance).

Usage : python generer_scenarios.py [dossier_sortie]
"""
import csv, json, os, random, sys, unicodedata
from datetime import date, timedelta

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
GROS_FICHIER = "--gros-fichier" in sys.argv  # fichier de plus de 20 Mo (RG-IMP-01), non livré dans l'archive
OUT = ARGS[0] if ARGS else "scenarios_csv"
os.makedirs(OUT, exist_ok=True)

COLS = ["date", "cellule", "site", "region", "trafic", "taux_coupure",
        "debit", "latence", "disponibilite"]
SEP = ";"
DEBUT = date(2026, 11, 1)
attendus = {}  # résultats attendus calculés, écrits dans resultats_attendus.json


# ---------------------------------------------------------------- outils
def cellules(spec):
    """spec = [(region, [nb_cellules_par_site, ...]), ...] -> liste de dicts"""
    out, n = [], 0
    for region, sites in spec:
        for s, nb in enumerate(sites, 1):
            for _ in range(nb):
                n += 1
                code = unicodedata.normalize("NFKD", region).encode("ascii", "ignore").decode()
                out.append({"cellule": f"CELL_{n:03d}",
                            "site": f"Site_{code}_{s:02d}", "region": region})
    return out


def profil(rng, cel):
    cel["base_trafic"] = rng.randint(220, 480)
    cel["base_debit"] = rng.uniform(24, 34)
    return cel


def ligne(rng, jour, cel):
    we = 0.85 if jour.weekday() >= 5 else 1.0
    return {
        "date": jour.isoformat(), "cellule": cel["cellule"], "site": cel["site"],
        "region": cel["region"],
        "trafic": round(cel["base_trafic"] * we * rng.uniform(0.93, 1.07)),
        "taux_coupure": round(rng.uniform(0.3, 1.2), 2),
        "debit": round(cel["base_debit"] / we * rng.uniform(0.9, 1.1), 1),
        "latence": round(rng.uniform(42, 62)),
        "disponibilite": round(min(100.0, rng.uniform(99.85, 100.02)), 2),
    }


def jeu(rng, cels, nb_jours, debut=DEBUT):
    return [ligne(rng, debut + timedelta(d), c) for d in range(nb_jours) for c in cels]


def trouver(rows, dt, cel):
    return next(r for r in rows if r["date"] == dt and r["cellule"] == cel)


def ecrire(nom, rows, cols=COLS, sep=SEP, encoding="utf-8"):
    with open(os.path.join(OUT, nom), "w", newline="", encoding=encoding) as f:
        w = csv.writer(f, delimiter=sep)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def num_ligne(rows, r):
    return next(i for i, x in enumerate(rows) if x is r) + 2  # +1 en-tête, +1 base 1


# ======================================================== M2 - IMPORT
rng = random.Random(1)
CELS5 = [profil(rng, c) for c in cellules([("Tanger", [3]), ("Tétouan", [2])])]
nominal = jeu(rng, CELS5, 10)
ecrire("01_import_nominal.csv", nominal)
attendus["01_import_nominal.csv"] = {"lignes": 50, "chargees": 50, "rejetees": 0, "anomalies": 0}

ecrire("02_import_colonne_manquante.csv", nominal, cols=[c for c in COLS if c != "latence"])
ordre = ["cellule", "date", "region", "site", "debit", "trafic", "latence",
         "disponibilite", "taux_coupure", "commentaire"]
ecrire("03_import_colonnes_ordre_different.csv", nominal, cols=ordre)
ecrire("04_import_separateur_virgule.csv", nominal, sep=",")
open(os.path.join(OUT, "05_import_fichier_vide.csv"), "w").close()
ecrire("06_import_entete_seulement.csv", [])
latin = nominal  # mêmes données, encodées en Latin-1 (Windows-1252)
ecrire("07_import_encodage_latin1.csv", latin, encoding="cp1252")
with open(os.path.join(OUT, "08_import_faux_csv.csv"), "w", encoding="utf-8") as f:
    json.dump({"date": "2026-11-01", "cellule": "CELL_001", "trafic": 300}, f, indent=2)

# ======================================================== M3 - ETL
rng = random.Random(2)
rows = jeu(rng, [profil(rng, c) for c in cellules([("Tanger", [3]), ("Tétouan", [2])])], 10)
erreurs = []  # (ligne_obj, type, action attendue)

def err(dt, cel, modif, typ, action):
    r = trouver(rows, dt, cel)
    r.update(modif)
    erreurs.append((r, typ, action))

err("2026-11-01", "CELL_003", {"date": "01/11/2026"}, "date au format JJ/MM/AAAA", "corrigée en 2026-11-01")
err("2026-11-04", "CELL_001", {"date": "04/11/2026"}, "date au format JJ/MM/AAAA", "corrigée en 2026-11-04")
err("2026-11-06", "CELL_005", {"date": "2026/11/06"}, "date au format AAAA/MM/JJ (non accepté)", "ligne rejetée (DATE_INVALIDE)")
err("2026-11-02", "CELL_002", {"date": "2026-13-45"}, "date impossible", "ligne rejetée (DATE_INVALIDE)")
err("2026-11-02", "CELL_004", {"trafic": ""}, "case vide (trafic)", "valeur manquante signalée, ligne conservée")
err("2026-11-05", "CELL_002", {"latence": ""}, "case vide (latence)", "valeur manquante signalée, ligne conservée")
err("2026-11-08", "CELL_004", {"debit": ""}, "case vide (debit)", "valeur manquante signalée, ligne conservée")
err("2026-11-07", "CELL_001", {"trafic": "N/A"}, "texte dans un nombre (trafic = N/A)", "ligne rejetée (VALEUR_INVALIDE)")
err("2026-11-03", "CELL_005", {"disponibilite": 150.0}, "valeur impossible (disponibilite = 150)", "ligne rejetée (VALEUR_INVALIDE)")
err("2026-11-09", "CELL_003", {"taux_coupure": -2.5}, "valeur impossible (taux_coupure négatif)", "ligne rejetée (VALEUR_INVALIDE)")
err("2026-11-10", "CELL_002", {"cellule": ""}, "identifiant de cellule vide", "ligne rejetée (MANQUANT_CLE)")
r = trouver(rows, "2026-11-05", "CELL_004"); r["latence"] = str(r["latence"]) + ",5"
erreurs.append((r, "virgule décimale (latence)", "corrigée en point décimal"))
err("2026-11-08", "CELL_003", {"cellule": " cell_003 "}, "espaces et minuscules (cellule)", "corrigée en CELL_003")
err("2026-11-09", "CELL_001", {"cellule": "cell_001"}, "minuscules (cellule)", "corrigée en CELL_001")
for dt, cel in [("2026-11-03", "CELL_001"), ("2026-11-07", "CELL_005")]:
    o = trouver(rows, dt, cel); i = rows.index(o); c = dict(o); rows.insert(i + 1, c)
    erreurs.append((c, f"doublon exact de la ligne {i + 2}", "ligne supprimée"))
ecrire("09_etl_erreurs_qualite.csv", rows)
rej = sum(1 for _, _, a in erreurs if a.startswith("ligne rejetée"))
dup = sum(1 for _, _, a in erreurs if a == "ligne supprimée")
cor = sum(1 for _, _, a in erreurs if a.startswith("corrigée"))
man = sum(1 for _, _, a in erreurs if a.startswith("valeur manquante"))
attendus["09_etl_erreurs_qualite.csv"] = {
    "lignes": len(rows), "doublons_supprimes": dup, "rejetees": rej, "corrigees": cor,
    "valeurs_manquantes": man, "chargees": len(rows) - dup - rej,
    "detail": sorted([(num_ligne(rows, r), t, a) for r, t, a in erreurs])}

base = nominal[:10]
invalides = [dict(base[0], date="pas-une-date"), dict(base[1], cellule=""),
             dict(base[2], disponibilite=250), dict(base[3], taux_coupure=-1),
             dict(base[4], debit="rapide"), dict(base[5], latence=-30),
             dict(base[6], date="2026-02-30"), dict(base[7], taux_coupure=180),
             dict(base[8], trafic=-500), dict(base[9], date="", cellule="")]
ecrire("10_etl_tout_invalide.csv", invalides)
attendus["10_etl_tout_invalide.csv"] = {"lignes": 10, "chargees": 0, "rejetees": 10}

# Plus de 50 % de lignes rejetées : import Échoué, rien n'est chargé (RG-IMP-06)
rng = random.Random(9)
rows = jeu(rng, [profil(rng, c) for c in cellules([("Tanger", [2])])], 10)  # 20 lignes
for i, modif in enumerate([{"disponibilite": 120}, {"taux_coupure": -3}, {"debit": "abc"},
        {"date": "2026-13-01"}, {"cellule": ""}, {"latence": -10}, {"disponibilite": 101},
        {"taux_coupure": 150}, {"trafic": -1}, {"date": "pas-une-date"}, {"site": ""},
        {"latence": "lent"}]):
    rows[i].update(modif)  # 12 premières lignes invalides sur 20
ecrire("17_etl_plus_de_50_pct_rejets.csv", rows)
attendus["17_etl_plus_de_50_pct_rejets.csv"] = {"lignes": 20, "rejetees": 12, "chargees": 0, "statut": "Échoué"}

# ======================================================== M5 / M6 - ANOMALIES
rng = random.Random(3)
rows = jeu(rng, [profil(rng, c) for c in cellules([("Tanger", [3]), ("Tétouan", [2])])], 10)
anos = []
def ano(dt, cel, modif, desc, gravite, reco):
    r = trouver(rows, dt, cel); r.update(modif); anos.append((r, desc, gravite, reco))
ano("2026-11-08", "CELL_001", {"taux_coupure": 2.5}, "taux_coupure 2,5 %", "faible", "surveiller la cellule, vérifier les alarmes")
ano("2026-11-08", "CELL_002", {"taux_coupure": 4.0}, "taux_coupure 4,0 %", "moyenne", "analyser les coupures (couverture, interférences, handovers)")
ano("2026-11-08", "CELL_003", {"taux_coupure": 8.2}, "taux_coupure 8,2 %", "critique", "intervention rapide sur la cellule")
ano("2026-11-09", "CELL_004", {"latence": 140}, "latence 140 ms", "moyenne", "vérifier la transmission / le lien du site")
ano("2026-11-09", "CELL_005", {"disponibilite": 93.5}, "disponibilite 93,5 %", "critique", "panne probable : intervention sur site (alimentation, matériel)")
ano("2026-11-10", "CELL_005", {"debit": 6.0}, "debit 6,0 Mbit/s", "moyenne", "vérifier la charge et la qualité radio de la cellule")
ecrire("11_anomalies_seuils.csv", rows)
attendus["11_anomalies_seuils.csv"] = {"lignes": len(rows), "anomalies": len(anos),
    "detail": sorted([(num_ligne(rows, r), r["cellule"], r["date"], d, g, rc) for r, d, g, rc in anos])}

rng = random.Random(4)
cels = [profil(rng, c) for c in cellules([("Tanger", [3])])]
rows = jeu(rng, cels, 30)
for r in rows:
    if r["cellule"] == "CELL_003" and r["date"] < "2026-11-25":
        r["taux_coupure"] = round(rng.uniform(0.3, 0.6), 2)      # cellule très stable avant
    if r["date"] >= "2026-11-25":
        if r["cellule"] == "CELL_002":
            r["debit"] = round(r["debit"] * 0.5, 1)              # -50 % mais > 10 Mbit/s
        if r["cellule"] == "CELL_003":
            r["taux_coupure"] = round(rng.uniform(1.6, 1.9), 2)  # x3 environ mais < 2 % (plancher de RG-ANO-04)
trouver(rows, "2026-11-25", "CELL_003")["taux_coupure"] = 2.00     # x2 et pile au plancher : écart, mais pas de seuil (> 2)
ecrire("12_anomalies_ecart_historique.csv", rows)
attendus["12_anomalies_ecart_historique.csv"] = {
    "lignes": len(rows), "anomalies_par_seuil": 0,
    "min_debit_CELL_002_apres": min(r["debit"] for r in rows if r["cellule"] == "CELL_002" and r["date"] >= "2026-11-25"),
    "max_coupure_CELL_003_apres": max(r["taux_coupure"] for r in rows if r["cellule"] == "CELL_003" and r["date"] >= "2026-11-25")}

rng = random.Random(5)
cels = [profil(rng, c) for c in cellules([("Casablanca", [3])])]
rows = jeu(rng, cels, 14)
for r in rows:
    if r["cellule"] == "CELL_002" and r["date"] >= "2026-11-10":
        r["trafic"] = round(r["trafic"] * 1.8)
        r["debit"] = round(r["debit"] / 5, 1)
        r["latence"] = round(r["latence"] * 2.5)
ecrire("13_anomalies_saturation.csv", rows)
attendus["13_anomalies_saturation.csv"] = {"lignes": len(rows), "cellule": "CELL_002", "jours": "2026-11-10 au 2026-11-14"}

lim = [  # (cellule, modif, anomalie attendue ?)
    ("CELL_001", {"taux_coupure": 2.00}, False), ("CELL_002", {"taux_coupure": 2.01}, True),
    ("CELL_003", {"debit": 10.0}, False), ("CELL_004", {"debit": 9.9}, True),
    ("CELL_005", {"latence": 100}, False), ("CELL_006", {"latence": 101}, True),
    ("CELL_007", {"disponibilite": 99.00}, False), ("CELL_008", {"disponibilite": 98.99}, True),
    ("CELL_009", {"taux_coupure": 0, "disponibilite": 100}, False),
    ("CELL_010", {"taux_coupure": 100}, True),
    ("CELL_011", {"disponibilite": 0}, True),
]
rng = random.Random(6)
cels = [profil(rng, c) for c in cellules([("Rabat", [3, 3, 3, 2])])]
rows = []
for c, (cel, modif, _) in zip(cels, lim):
    r = ligne(rng, DEBUT, c); r.update(modif); rows.append(r)
ecrire("14_anomalies_valeurs_limites.csv", rows)
attendus["14_anomalies_valeurs_limites.csv"] = {"lignes": len(rows), "chargees": len(rows), "rejetees": 0,
    "anomalies": sum(1 for *_, a in lim if a),
    "detail": [(i + 2, cel, modif, "anomalie" if a else "pas d'anomalie") for i, (cel, modif, a) in enumerate(lim)]}

# ======================================================== M4 - TABLEAU DE BORD
rng = random.Random(7)
spec = [(r, [3, 3]) for r in ["Tanger", "Tétouan", "Casablanca", "Rabat", "Marrakech", "Fès"]]
cels = [profil(rng, c) for c in cellules(spec)]
mauvaises = {"CELL_014": (1.5, 1.9), "CELL_027": (1.3, 1.7), "CELL_005": (1.2, 1.5)}
rows = jeu(rng, cels, 30)
for r in rows:
    if r["cellule"] in mauvaises:
        r["taux_coupure"] = round(rng.uniform(*mauvaises[r["cellule"]]), 2)
ecrire("15_dashboard_multi_regions.csv", rows)
# résultats attendus : moyennes par région et classement des cellules
par_reg, par_cel = {}, {}
for r in rows:
    par_reg.setdefault(r["region"], []).append(r)
    par_cel.setdefault(r["cellule"], []).append(r["taux_coupure"])
moy = lambda l, k: round(sum(x[k] for x in l) / len(l), 2)
with open(os.path.join(OUT, "15_dashboard_resultats_attendus.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter=SEP)
    w.writerow(["region", "nb_lignes", "trafic_total", "taux_coupure_moyen", "debit_moyen", "latence_moyenne", "disponibilite_moyenne"])
    for reg, l in par_reg.items():
        w.writerow([reg, len(l), sum(x["trafic"] for x in l), moy(l, "taux_coupure"), moy(l, "debit"), moy(l, "latence"), moy(l, "disponibilite")])
    w.writerow([])
    w.writerow(["classement", "cellule", "taux_coupure_moyen_30j"])
    top = sorted(par_cel.items(), key=lambda kv: -sum(kv[1]) / len(kv[1]))[:5]
    for i, (c, v) in enumerate(top, 1):
        w.writerow([i, c, round(sum(v) / len(v), 2)])
attendus["15_dashboard_multi_regions.csv"] = {"lignes": len(rows), "cellules": len(cels), "regions": 6,
    "jours": 30, "top3_coupure": [c for c, _ in top[:3]], "anomalies": 0}

# ======================================================== PERFORMANCE
rng = random.Random(8)
spec = [(r, [3] * 28) for r in ["Tanger", "Tétouan", "Casablanca", "Rabat", "Marrakech", "Fès"]]
cels = [profil(rng, c) for c in cellules(spec)][:500]
rows = jeu(rng, cels, 100, debut=date(2026, 8, 1))  # dates passées : une date future est rejetée (RG-ETL-06)
ecrire("16_performance_50000_lignes.csv", rows)
attendus["16_performance_50000_lignes.csv"] = {"lignes": len(rows), "cellules": len(cels), "jours": 100}

# ======================================================== SCORE DE QUALITÉ DE SERVICE (RG-KPI-05)
def composante(v, zero, cent):
    return max(0.0, min(100.0, (v - zero) / (cent - zero) * 100))

def score_qos(r):
    return round(0.30 * composante(r["disponibilite"], 95, 99.9) + 0.30 * composante(r["taux_coupure"], 5, 0)
                 + 0.20 * composante(r["latence"], 100, 20) + 0.20 * composante(r["debit"], 10, 20), 2)

with open(os.path.join(OUT, "01_import_nominal_scores_attendus.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter=SEP)
    w.writerow(["date", "cellule", "score_qos_attendu"])
    for r in nominal:
        w.writerow([r["date"], r["cellule"], score_qos(r)])

# ======================================================== ETL : RÈGLES AVANCÉES
def ligne_fixe(cel, site, region, dt, **modif):
    r = {"date": dt, "cellule": cel, "site": site, "region": region, "trafic": 300,
         "taux_coupure": 0.8, "debit": 28.0, "latence": 50, "disponibilite": 99.95}
    r.update(modif)
    return r

def ecrire_avec_attendus(nom, lignes):
    """lignes = [(ligne, résultat attendu)] ; le n° de ligne est calculé (ligne 1 = en-tête)."""
    ecrire(nom, [l for l, _ in lignes])
    attendus[nom] = {"detail": [(i + 2, l["cellule"], l["date"], res) for i, (l, res) in enumerate(lignes)]}
    return attendus[nom]

T1, T2 = ("Site_Tanger_01", "Tanger"), ("Site_Tanger_02", "Tanger")

# 18 : dates avec heure, même clé, KPI vides, champs obligatoires
a = ecrire_avec_attendus("18_etl_dates_et_cles.csv", [
    (ligne_fixe("CELL_001", *T1, "2026-11-01 08:00"), "chargée (date avec heure HH:MM)"),
    (ligne_fixe("CELL_001", *T1, "2026-11-01 14:30:00"), "chargée (date avec heure HH:MM:SS)"),
    (ligne_fixe("CELL_001", *T1, "01/11/2026 20:00"), "chargée, corrigée (JJ/MM/AAAA HH:MM, convertie en 2026-11-01 20:00)"),
    (ligne_fixe("CELL_001", *T1, "2026-11-02"), "doublon supprimé (même clé que la ligne 7, valeurs différentes : la dernière est gardée)"),
    (ligne_fixe("CELL_002", *T1, "2026-11-02"), "chargée"),
    (ligne_fixe("CELL_001", *T1, "2026-11-02", taux_coupure=1.1, debit=26.5), "chargée (remplace la ligne 5 : dernière du fichier)"),
    (ligne_fixe("CELL_002", *T1, "2027-06-15"), "rejetée (DATE_INVALIDE : date future)"),
    (ligne_fixe("CELL_002", *T1, "2026-11-03", trafic="", debit="", latence=""), "rejetée (TROP_DE_VIDES : 3 KPI vides sur 5)"),
    (ligne_fixe("CELL_002", *T1, "2026-11-04", trafic="", latence=""), "chargée, incomplète (2 KPI vides : valeurs NULL)"),
    (ligne_fixe("CELL_002", "", "Tanger", "2026-11-05"), "rejetée (MANQUANT_CLE : site vide)"),
    (ligne_fixe("CELL_002", "Site_Tanger_01", "", "2026-11-06"), "rejetée (MANQUANT_CLE : région vide)"),
    (ligne_fixe("CELL_002", *T1, "2026/11/07"), "rejetée (DATE_INVALIDE : format AAAA/MM/JJ non accepté)"),
    (ligne_fixe("CELL_002", *T1, "2026-11-08"), "chargée"),
])
a.update({"lignes": 13, "doublons_supprimes": 1, "rejetees": 5, "chargees": 7, "corrigees": 1,
          "lignes_incompletes": 1, "statut": "Partiel"})

# 19 : unités à convertir et bornes de validité
R1, R2, R3 = ("Site_Rabat_01", "Rabat"), ("Site_Rabat_02", "Rabat"), ("Site_Rabat_03", "Rabat")
a = ecrire_avec_attendus("19_etl_unites_et_bornes.csv", [
    (ligne_fixe("CELL_001", *R1, "2026-11-01", debit="5200 kbit/s"), "chargée, corrigée (debit = 5,2 Mbit/s)"),
    (ligne_fixe("CELL_002", *R1, "2026-11-01", debit="0,03 Gbit/s"), "chargée, corrigée (debit = 30 Mbit/s)"),
    (ligne_fixe("CELL_003", *R1, "2026-11-01", latence="0,045 s"), "chargée, corrigée (latence = 45 ms)"),
    (ligne_fixe("CELL_004", *R2, "2026-11-01", trafic="307200 Mo"), "chargée, corrigée (trafic = 300 Go)"),
    (ligne_fixe("CELL_005", *R2, "2026-11-01", trafic="0,3 To"), "chargée, corrigée (trafic = 307,2 Go)"),
    (ligne_fixe("CELL_006", *R2, "2026-11-01", taux_coupure="1,2 %", disponibilite="99,9 %"), "chargée, corrigée (taux_coupure = 1,2 ; disponibilite = 99,9)"),
    (ligne_fixe("CELL_007", *R3, "2026-11-01", latence=5000), "chargée (5 000 ms = borne haute valide)"),
    (ligne_fixe("CELL_008", *R3, "2026-11-01", latence=5001), "rejetée (VALEUR_INVALIDE : latence > 5 000 ms)"),
    (ligne_fixe("CELL_009", *R3, "2026-11-01", debit=10000), "chargée (10 000 Mbit/s = borne haute valide)"),
    (ligne_fixe("CELL_010", *R3, "2026-11-01", debit=10001), "rejetée (VALEUR_INVALIDE : débit > 10 000 Mbit/s)"),
    (ligne_fixe("CELL_011", *R3, "2026-11-01", trafic="N/A"), "rejetée (VALEUR_INVALIDE : valeur non numérique)"),
    (ligne_fixe("CELL_012", *R3, "2026-11-01"), "chargée"),
])
a.update({"lignes": 12, "doublons_supprimes": 0, "rejetees": 3, "chargees": 9, "corrigees": 6, "statut": "Partiel"})

# 20 : cellule rattachée au mauvais site (à importer après 01)
a = ecrire_avec_attendus("20_etl_site_incoherent.csv", [
    (ligne_fixe("CELL_001", "Site_Tetouan_01", "Tétouan", "2026-11-11"), "rejetée (SITE_INCOHERENT : CELL_001 appartient à Site_Tanger_01)"),
    (ligne_fixe("CELL_002", "Site_Tanger_01", "Tanger", "2026-11-11"), "chargée"),
    (ligne_fixe("CELL_006", "Site_Tanger_01", "Tanger", "2026-11-11"), "chargée (nouvelle cellule créée dans le référentiel)"),
])
a.update({"precondition": "importer 01 d'abord", "lignes": 3, "rejetees": 1, "chargees": 2, "statut": "Partiel"})

# 21 : mise à jour de valeurs déjà en base (à importer après 01)
maj = []
for r in nominal:
    if r["date"] == "2026-11-10":
        maj.append((dict(r), "ignorée (identique à la base)"))
for r in nominal:
    if r["date"] == "2026-11-09":
        maj.append((dict(r, taux_coupure=round(r["taux_coupure"] + 0.5, 2)), "remplace la valeur en base (ancienne valeur tracée dans le journal)"))
for r in nominal:
    if r["date"] == "2026-11-10":
        maj.append((dict(r, date="2026-11-11"), "chargée (nouvelle observation)"))
a = ecrire_avec_attendus("21_etl_mise_a_jour.csv", maj)
a.update({"precondition": "importer 01 d'abord", "lignes": 15, "ignorees": 5, "remplacees": 5, "nouvelles": 5,
          "rejetees": 0, "mesures_en_base_apres": 55, "statut": "Réussi"})

# 22 : fichier de plus de 20 Mo (RG-IMP-01), seulement avec --gros-fichier
if GROS_FICHIER:
    rng = random.Random(10)
    spec = [(r, [3] * 23) for r in ["Tanger", "Tétouan", "Casablanca", "Rabat", "Marrakech", "Fès"]]
    cels = [profil(rng, c) for c in cellules(spec)][:400]
    ecrire("22_import_trop_gros.csv", jeu(rng, cels, 1000, debut=date(2023, 1, 1)))
    taille = os.path.getsize(os.path.join(OUT, "22_import_trop_gros.csv"))
    attendus["22_import_trop_gros.csv"] = {"taille_octets": taille, "statut": "Refusé", "motif": "taille > 20 Mo"}

with open(os.path.join(OUT, "resultats_attendus.json"), "w", encoding="utf-8") as f:
    json.dump(attendus, f, ensure_ascii=False, indent=2, default=str)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "detail"} for k, v in attendus.items()}, ensure_ascii=False, indent=1))
