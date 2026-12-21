"""Détection des dépassements de seuils (US-23).

Après chaque import réussi ou partiel, chaque mesure chargée par cet import est comparée aux
seuils ACTIFS de son indicateur (US-22). Une mesure qui dépasse au moins un seuil devient une
anomalie de type SEUIL, avec la gravité du seuil le plus grave dépassé :
taux de coupure 4 % avec « > 2 faible », « > 3 moyenne », « > 5 critique » → anomalie MOYENNE.

- Une valeur vide n'est jamais une anomalie.
- La comparaison est stricte ou non selon l'opérateur du seuil : 2,00 n'est pas « > 2 ».
- Une seule anomalie par mesure et par indicateur (contrainte uk_anomalie_mesure_ind_type).
- Une mesure remplacée par un nouvel import est réévaluée : son anomalie est mise à jour, ou passe
  à RESOLUE si la nouvelle valeur ne dépasse plus aucun seuil (aucune anomalie n'est supprimée,
  les recommandations y font référence).
- Les anomalies des autres imports ne changent pas quand l'administrateur modifie les seuils.
"""

import operator

from sqlalchemy.engine import Connection

from app.anomalies import depot
from app.seuils.regles import RANG_GRAVITE

TYPE_DETECTION = "SEUIL"

# Indicateur → colonne de MESURE_KPI
COLONNES = {
    "TRAFIC": "trafic_go",
    "TAUX_COUPURE": "taux_coupure_pct",
    "DEBIT": "debit_mbps",
    "LATENCE": "latence_ms",
    "DISPONIBILITE": "disponibilite_pct",
}

_COMPARAISONS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}

# Champs d'une anomalie recalculés à chaque détection
CHAMPS = ("id_seuil", "valeur_observee", "valeur_reference", "gravite")


def depasse(valeur: float | None, operateur: str, seuil: float) -> bool:
    """La valeur franchit-elle le seuil ? Une valeur vide ne franchit rien."""
    return valeur is not None and _COMPARAISONS[operateur](valeur, seuil)


def seuil_le_plus_grave(valeur: float | None, seuils: list[dict]) -> dict | None:
    """Parmi les seuils d'un indicateur, le plus grave que la valeur dépasse (None si aucun)."""
    depasses = [s for s in seuils if depasse(valeur, s["operateur"], s["valeur"])]
    return max(depasses, key=lambda s: RANG_GRAVITE[s["gravite"]], default=None)


def anomalies_attendues(mesures: list[dict], seuils: list[dict]) -> dict[tuple, dict]:
    """Anomalies que les mesures doivent avoir : {(id_mesure, indicateur): champs}.

    seuils : seuils ACTIFS seulement (les seuils désactivés ne détectent plus rien).
    """
    par_indicateur: dict[str, list[dict]] = {}
    for seuil in seuils:
        par_indicateur.setdefault(seuil["indicateur"], []).append(seuil)

    attendues = {}
    for mesure in mesures:
        for indicateur, seuils_indicateur in par_indicateur.items():
            valeur = mesure[COLONNES[indicateur]]
            seuil = seuil_le_plus_grave(valeur, seuils_indicateur)
            if seuil is not None:
                attendues[(mesure["id_mesure"], indicateur)] = {
                    "id_seuil": seuil["id_seuil"],
                    "valeur_observee": valeur,
                    "valeur_reference": seuil["valeur"],
                    "gravite": seuil["gravite"],
                }
    return attendues


def comparer(
    existantes: dict[tuple, dict], attendues: dict[tuple, dict]
) -> tuple[list[dict], list[dict], list[int]]:
    """Écart entre les anomalies déjà en base et celles attendues.

    Renvoie (à créer, à modifier, identifiants à résoudre) :
    - à créer : attendue mais absente ;
    - à modifier : présente mais avec d'autres valeurs, ou RESOLUE alors qu'elle est de nouveau
      attendue (elle redevient ACTIVE) ;
    - à résoudre : ACTIVE mais plus attendue (la mesure ne dépasse plus aucun seuil).
    """
    a_creer, a_modifier, a_resoudre = [], [], []
    for (id_mesure, indicateur), champs in attendues.items():
        existante = existantes.get((id_mesure, indicateur))
        if existante is None:
            a_creer.append({"id_mesure": id_mesure, "indicateur": indicateur, **champs})
        elif existante["statut"] != "ACTIVE" or any(
            existante[champ] != champs[champ] for champ in CHAMPS
        ):
            a_modifier.append({"id_anomalie": existante["id_anomalie"], **champs})
    for cle, existante in existantes.items():
        if cle not in attendues and existante["statut"] == "ACTIVE":
            a_resoudre.append(existante["id_anomalie"])
    return a_creer, a_modifier, a_resoudre


def detecter_import(connexion: Connection, id_import: int) -> dict | None:
    """Détecte les dépassements de seuils des mesures de l'import, dans la transaction donnée.

    Renvoie les compteurs {nb_creees, nb_modifiees, nb_resolues}, ou None si l'import n'existe
    pas. L'import est verrouillé : deux détections du même import ne se croisent pas.
    """
    if not depot.verrouiller_import(connexion, id_import):
        return None
    attendues = anomalies_attendues(
        depot.mesures_de_l_import(connexion, id_import), depot.seuils_actifs(connexion)
    )
    existantes = depot.anomalies_de_l_import(connexion, id_import, TYPE_DETECTION)
    a_creer, a_modifier, a_resoudre = comparer(existantes, attendues)
    depot.creer_anomalies(connexion, a_creer, TYPE_DETECTION)
    depot.modifier_anomalies(connexion, a_modifier)
    depot.resoudre_anomalies(connexion, a_resoudre)
    return {
        "id_import": id_import,
        "nb_creees": len(a_creer),
        "nb_modifiees": len(a_modifier),
        "nb_resolues": len(a_resoudre),
    }
