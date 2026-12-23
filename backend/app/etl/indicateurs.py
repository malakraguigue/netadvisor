"""Indicateurs dérivés d'une mesure (US-14) : score de qualité de service et variation.

- Le score est calculé par l'ETL et enregistré dans MESURE_KPI.score_qos.
- La variation n'est pas enregistrée : elle est calculée à la lecture, en SQL, par la route
  GET /kpi/variations (app/kpi/depot.py). Enregistrée, elle deviendrait fausse sans qu'on le voie
  après l'import de mesures plus anciennes. variation() reste la référence de la formule : un test
  vérifie que le SQL donne les mêmes valeurs.
- L'indice de charge (RG-KPI-04) est calculé à l'affichage.
"""
import pandas as pd

# RG-KPI-05 : indicateur -> (poids, valeur qui donne 0, valeur qui donne 100)
COMPOSANTES_SCORE = {
    "disponibilite_pct": (0.30, 95, 99.9),
    "taux_coupure_pct": (0.30, 5, 0),
    "latence_ms": (0.20, 100, 20),
    "debit_mbps": (0.20, 10, 20),
}


def score_qos(mesures: pd.DataFrame) -> pd.Series:
    """Score de 0 à 100 de chaque ligne (RG-KPI-05), arrondi à 0,01.

    À confirmer : si un des 4 indicateurs est vide, le score est vide (la règle ne le précise pas).
    """
    total = pd.Series(0.0, index=mesures.index)
    for nom, (poids, zero, cent) in COMPOSANTES_SCORE.items():
        valeurs = pd.to_numeric(mesures[nom], errors="coerce")
        total += poids * ((valeurs - zero) / (cent - zero) * 100).clip(0, 100)
    return total.round(2)


def variation(mesures: pd.DataFrame, indicateur: str) -> pd.Series:
    """Variation en % par rapport à la mesure précédente de la même cellule (RG-KPI-03).

    Vide pour la première mesure d'une cellule, ou si la valeur précédente est vide ou nulle.
    """
    triees = mesures.sort_values(["code_cellule", "date_mesure"])
    valeurs = pd.to_numeric(triees[indicateur], errors="coerce")
    precedentes = valeurs.groupby(triees["code_cellule"]).shift()
    precedentes = precedentes.mask(precedentes == 0)
    return ((valeurs - precedentes) / precedentes * 100).reindex(mesures.index)
