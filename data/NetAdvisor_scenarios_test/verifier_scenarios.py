"""Vérification indépendante des fichiers de scénarios, d'après les règles de gestion."""
import csv, re, sys, json
from datetime import date, datetime

D = sys.argv[1]
AUJ = date.today()  # une date future est rejetée (RG-ETL-06)
COLS = ["date", "cellule", "site", "region", "trafic", "taux_coupure", "debit", "latence", "disponibilite"]
KPI = COLS[4:]
UNITES = {"debit": {"kbit/s": 1e-3, "mbit/s": 1, "gbit/s": 1e3},
          "latence": {"s": 1e3, "ms": 1}, "trafic": {"mo": 1 / 1024, "go": 1, "to": 1024}}


def lire(f, enc="utf-8"):
    return list(csv.DictReader(open(f"{D}/{f}", encoding=enc), delimiter=";"))


def date_ok(s):
    s = s.strip()
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})( \d{2}:\d{2}(:\d{2})?)?", s)
    if not m:
        return None, False
    d = m.group(1)
    try:
        dt = datetime.strptime(d, "%Y-%m-%d") if "-" in d else datetime.strptime(d, "%d/%m/%Y")
    except ValueError:
        return None, False
    if dt.date() > AUJ:
        return None, False
    return s, ("/" in d)


def num(col, v):
    v = v.strip()
    if v == "":
        return None, False
    corr = False
    if v.endswith("%"):
        v, corr = v[:-1].strip(), True
    m = re.fullmatch(r"(-?[\d.,]+)\s*([a-zA-Z/]+)?", v)
    if not m:
        raise ValueError
    n, u = m.group(1), m.group(2)
    if "," in n:
        n, corr = n.replace(",", "."), True
    x = float(n)
    if u:
        x *= UNITES[col][u.lower()]
        corr = True
    return x, corr


def etl(rows):
    res = {"lues": len(rows), "rejetees": 0, "doublons": 0, "corrigees": 0, "incompletes": 0, "motifs": []}
    propres = []
    for i, r in enumerate(rows, 2):
        corr = False
        d, c = date_ok(r["date"]); corr |= c
        if d is None:
            res["rejetees"] += 1; res["motifs"].append((i, "DATE_INVALIDE")); continue
        cel = r["cellule"].strip()
        if not cel or not r["site"].strip() or not r["region"].strip():
            res["rejetees"] += 1; res["motifs"].append((i, "MANQUANT_CLE")); continue
        corr |= cel != cel.upper()
        vals, vides, bad = {}, 0, False
        for k in KPI:
            try:
                x, c = num(k, r[k]); corr |= c
            except Exception:
                bad = True; break
            vals[k] = x
            if x is None:
                vides += 1; continue
            if k in ("taux_coupure", "disponibilite") and not 0 <= x <= 100: bad = True
            if k in ("trafic", "debit", "latence") and x < 0: bad = True
            if k == "latence" and x > 5000: bad = True
            if k == "debit" and x > 10000: bad = True
        if bad:
            res["rejetees"] += 1; res["motifs"].append((i, "VALEUR_INVALIDE")); continue
        if vides > 2:
            res["rejetees"] += 1; res["motifs"].append((i, "TROP_DE_VIDES")); continue
        res["incompletes"] += vides > 0
        res["corrigees"] += corr
        propres.append(((cel.upper(), d), tuple(vals.values())))
    vus = {}
    for cle, v in propres:
        if cle in vus:
            res["doublons"] += 1
        vus[cle] = v
    res["chargees"] = len(vus)
    if res["rejetees"] > res["lues"] / 2:
        res["statut"], res["chargees"] = "Échoué", 0
    else:
        res["statut"] = "Partiel" if res["rejetees"] else "Réussi"
    assert res["lues"] == res["chargees"] + res["rejetees"] + res["doublons"] or res["statut"] == "Échoué"
    return res


att = json.load(open(f"{D}/resultats_attendus.json"))
ok = True
def compare(nom, cle_att, val):
    global ok
    a = att[nom].get(cle_att)
    flag = "OK " if a == val else "ERREUR"
    ok &= a == val
    print(f"  {flag} {cle_att}: attendu {a}, recalculé {val}")

for nom, cles in [("09_etl_erreurs_qualite.csv", {"rejetees": "rejetees", "doublons_supprimes": "doublons", "chargees": "chargees", "corrigees": "corrigees"}),
                  ("17_etl_plus_de_50_pct_rejets.csv", {"rejetees": "rejetees", "chargees": "chargees", "statut": "statut"}),
                  ("18_etl_dates_et_cles.csv", {"rejetees": "rejetees", "doublons_supprimes": "doublons", "chargees": "chargees", "corrigees": "corrigees", "lignes_incompletes": "incompletes", "statut": "statut"}),
                  ("19_etl_unites_et_bornes.csv", {"rejetees": "rejetees", "chargees": "chargees", "corrigees": "corrigees", "statut": "statut"}),
                  ("10_etl_tout_invalide.csv", {"rejetees": "rejetees", "chargees": "chargees"}),
                  ("01_import_nominal.csv", {"chargees": "chargees", "rejetees": "rejetees"})]:
    r = etl(lire(nom))
    print(nom, r["statut"], r["motifs"])
    for ka, kr in cles.items():
        compare(nom, ka, r[kr])
r = etl(lire("07_import_encodage_latin1.csv", "cp1252"))
print("07 latin1:", r["statut"], r["chargees"], {x["region"] for x in lire("07_import_encodage_latin1.csv", "cp1252")})

# anomalies par seuil
def anomalies(rows):
    out = []
    for r in rows:
        c, d, l, a = (float(r[k]) for k in ("taux_coupure", "debit", "latence", "disponibilite"))
        if c > 2: out.append((r["cellule"], r["date"], "coupure", "faible" if c < 3 else "moyenne" if c <= 5 else "critique"))
        if d < 10: out.append((r["cellule"], r["date"], "debit", "moyenne"))
        if l > 100: out.append((r["cellule"], r["date"], "latence", "moyenne"))
        if a < 99: out.append((r["cellule"], r["date"], "dispo", "critique" if a < 95 else "moyenne"))
    return out
for f in ["01_import_nominal.csv", "11_anomalies_seuils.csv", "13_anomalies_saturation.csv", "14_anomalies_valeurs_limites.csv", "15_dashboard_multi_regions.csv", "16_performance_50000_lignes.csv", "12_anomalies_ecart_historique.csv"]:
    a = anomalies(lire(f))
    print(f, len(a), "anomalies de seuil", a if len(a) < 12 else "")

# règle d'écart avec plancher de 2 %
rows = lire("12_anomalies_ecart_historique.csv")
for cel in ["CELL_001", "CELL_002", "CELL_003"]:
    r = [x for x in rows if x["cellule"] == cel]
    flags = []
    for i in range(7, len(r)):
        md = sum(float(x["debit"]) for x in r[i - 7:i]) / 7
        mc = sum(float(x["taux_coupure"]) for x in r[i - 7:i]) / 7
        d, c = float(r[i]["debit"]), float(r[i]["taux_coupure"])
        if d < 0.6 * md: flags.append((r[i]["date"][-2:], "debit"))
        if c >= 2 * mc and c >= 2: flags.append((r[i]["date"][-2:], "coupure"))
    print("écart", cel, flags)

# scores
def comp(v, z, c): return max(0, min(100, (v - z) / (c - z) * 100))
sc = {(x["date"], x["cellule"]): float(x["score_qos_attendu"]) for x in lire("01_import_nominal_scores_attendus.csv")}
err = 0
for r in lire("01_import_nominal.csv"):
    s = 0.3 * comp(float(r["disponibilite"]), 95, 99.9) + 0.3 * comp(float(r["taux_coupure"]), 5, 0) + 0.2 * comp(float(r["latence"]), 100, 20) + 0.2 * comp(float(r["debit"]), 10, 20)
    err += abs(s - sc[(r["date"], r["cellule"])]) > 0.006
print("scores 01 : écarts", err, "sur", len(sc), "| min", min(sc.values()), "max", max(sc.values()))
print("RÉSULTAT GLOBAL :", "OK" if ok and not err else "ERREUR")
