"""Règles des seuils d'alerte et des paramètres de détection (US-22), sans base de données.

Un seuil dit quand une mesure devient une anomalie : « TAUX_COUPURE > 2 → FAIBLE ».
Les règles vérifiées ici empêchent l'administrateur d'enregistrer une configuration absurde :
- la valeur reste dans les bornes de l'indicateur (un pourcentage ne dépasse pas 100) ;
- le sens suit l'indicateur : on alerte quand le taux de coupure ou la latence MONTENT, quand le
  débit ou la disponibilité BAISSENT (le trafic accepte les deux sens) ;
- pour un indicateur, un seul seuil actif par gravité, tous dans le même sens, et plus la gravité
  est forte, plus le seuil est loin : TAUX_COUPURE > 2 (faible) < > 3 (moyenne) < > 5 (critique).
"""

from math import isfinite

OPERATEURS = (">", ">=", "<", "<=")
GRAVITES = ("FAIBLE", "MOYENNE", "CRITIQUE")
RANG_GRAVITE = {gravite: rang for rang, gravite in enumerate(GRAVITES)}

# Sens d'alerte : "haut" (> ou >=), "bas" (< ou <=), None (les deux sont permis)
INDICATEURS = {
    "TAUX_COUPURE": {
        "libelle": "Taux de coupure d'appels",
        "unite": "%",
        "sens": "haut",
        "max": 100,
    },
    "LATENCE": {"libelle": "Latence", "unite": "ms", "sens": "haut", "max": 10_000},
    "DEBIT": {"libelle": "Débit moyen", "unite": "Mbit/s", "sens": "bas", "max": 100_000},
    "DISPONIBILITE": {"libelle": "Disponibilité", "unite": "%", "sens": "bas", "max": 100},
    "TRAFIC": {"libelle": "Trafic", "unite": "Go", "sens": None, "max": 1_000_000_000},
}

# Paramètres de la détection par écart à l'historique : (minimum exclu, maximum inclus, entier)
PARAMETRES = {
    "BAISSE_DEBIT_PCT": (0, 99, False),
    "MULT_TAUX_COUPURE": (1, 100, False),
    "NB_JOURS_HISTORIQUE": (0, 90, True),
}


def sens(operateur: str) -> str:
    return "haut" if operateur.startswith(">") else "bas"


def erreur_valeur(indicateur: str, operateur: str, valeur: float) -> str | None:
    """Message d'erreur si le seuil seul est invalide, sinon None."""
    regle = INDICATEURS[indicateur]
    if not isfinite(valeur) or valeur <= 0:
        return "La valeur du seuil doit être un nombre supérieur à 0."
    if valeur > regle["max"]:
        return f"La valeur du seuil ne peut pas dépasser {regle['max']} {regle['unite']}."
    if regle["sens"] and sens(operateur) != regle["sens"]:
        attendu = "« > » ou « >= »" if regle["sens"] == "haut" else "« < » ou « <= »"
        return f"Pour « {regle['libelle']} », l'alerte se déclenche avec {attendu}."
    return None


def erreur_coherence(seuils_actifs: list[dict]) -> str | None:
    """Message d'erreur si les seuils actifs d'UN indicateur ne vont pas ensemble, sinon None.

    Chaque seuil : {"operateur", "valeur", "gravite"}.
    """
    gravites = [s["gravite"] for s in seuils_actifs]
    for gravite in GRAVITES:
        if gravites.count(gravite) > 1:
            return (
                f"Il existe déjà un seuil actif de gravité {gravite.lower()} pour cet indicateur."
            )
    if len({sens(s["operateur"]) for s in seuils_actifs}) > 1:
        return "Les seuils actifs d'un même indicateur doivent tous être dans le même sens."
    ordonnes = sorted(seuils_actifs, key=lambda s: RANG_GRAVITE[s["gravite"]])
    for moins_grave, plus_grave in zip(ordonnes, ordonnes[1:], strict=False):
        if sens(moins_grave["operateur"]) == "haut":
            en_ordre = plus_grave["valeur"] > moins_grave["valeur"]
        else:
            en_ordre = plus_grave["valeur"] < moins_grave["valeur"]
        if not en_ordre:
            fort, faible = plus_grave, moins_grave
            return (
                f"Le seuil {fort['gravite'].lower()} ({fort['valeur']:g}) doit être plus loin que "
                f"le seuil {faible['gravite'].lower()} ({faible['valeur']:g}) : une gravité plus "
                "forte correspond à un écart plus grand."
            )
    return None


def erreur_parametre(code: str, valeur: float) -> str | None:
    minimum, maximum, entier = PARAMETRES[code]
    if not isfinite(valeur) or not minimum < valeur <= maximum:
        return f"La valeur doit être supérieure à {minimum} et au plus égale à {maximum}."
    if entier and valeur != int(valeur):
        return "La valeur doit être un nombre entier de jours."
    return None
