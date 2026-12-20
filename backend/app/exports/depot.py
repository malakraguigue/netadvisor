"""Lecture des données traitées (MESURE_KPI et référentiel réseau) pour l'export CSV (US-09)."""
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA


@dataclass(frozen=True)
class Filtres:
    """Filtres de l'écran (RG-EXP-02). Un filtre vide (None) ne restreint rien."""

    date_debut: date | None = None
    date_fin: date | None = None  # incluse : toute la journée
    region: str | None = None
    site: str | None = None
    cellule: str | None = None

    def clause(self) -> tuple[str, dict]:
        """(conditions WHERE, paramètres) de la requête."""
        conditions, parametres = [], {}
        if self.date_debut:
            conditions.append("m.date_mesure >= :date_debut")
            parametres["date_debut"] = self.date_debut
        if self.date_fin:
            conditions.append("m.date_mesure < :lendemain_fin")
            parametres["lendemain_fin"] = self.date_fin + timedelta(days=1)
        for nom, colonne in (("region", "r.nom"), ("site", "s.code_site"), ("cellule", "c.code_cellule")):
            if valeur := getattr(self, nom):
                conditions.append(f"{colonne} = :{nom}")
                parametres[nom] = valeur
        return (" WHERE " + " AND ".join(conditions)) if conditions else "", parametres


_DEPUIS = (
    f"FROM {SCHEMA}.mesure_kpi m "
    f"JOIN {SCHEMA}.cellule c ON c.id_cellule = m.id_cellule "
    f"JOIN {SCHEMA}.site s ON s.id_site = c.id_site "
    f"JOIN {SCHEMA}.region r ON r.id_region = s.id_region"
)


def lister_mesures(connexion: Connection, filtres: Filtres, limite: int) -> list[dict]:
    """Mesures qui correspondent aux filtres, par date puis cellule ; au plus `limite` lignes."""
    where, parametres = filtres.clause()
    lignes = connexion.execute(
        text(
            "SELECT m.date_mesure, c.code_cellule, s.code_site, r.nom AS nom_region, m.trafic_go, "
            "m.taux_coupure_pct, m.debit_mbps, m.latence_ms, m.disponibilite_pct "
            f"{_DEPUIS}{where} ORDER BY m.date_mesure, c.code_cellule FETCH FIRST :limite ROWS ONLY"
        ),
        {**parametres, "limite": limite},
    ).mappings().all()
    return [dict(ligne) for ligne in lignes]


def lister_filtres(connexion: Connection) -> dict:
    """Valeurs proposées dans les listes de l'écran : régions, sites et cellules connus."""
    regions = connexion.execute(text(f"SELECT nom FROM {SCHEMA}.region ORDER BY nom")).scalars().all()
    sites = connexion.execute(
        text(
            f"SELECT s.code_site AS code, r.nom AS region FROM {SCHEMA}.site s "
            f"JOIN {SCHEMA}.region r ON r.id_region = s.id_region ORDER BY s.code_site"
        )
    ).mappings().all()
    cellules = connexion.execute(
        text(
            f"SELECT c.code_cellule AS code, s.code_site AS site FROM {SCHEMA}.cellule c "
            f"JOIN {SCHEMA}.site s ON s.id_site = c.id_site ORDER BY c.code_cellule"
        )
    ).mappings().all()
    return {
        "regions": list(regions),
        "sites": [dict(site) for site in sites],
        "cellules": [dict(cellule) for cellule in cellules],
    }
