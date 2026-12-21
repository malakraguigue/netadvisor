"""Matrice des droits par rôle (US-02).

PROVISOIRE : déduite des critères de US-02 et du prototype, en attendant la matrice des droits
de Dounia. Pour l'adapter, il suffit de modifier DROITS (et la même table côté front :
frontend/src/droits.js).

Codes des rôles : ceux de la table ROLE (ANALYSTE, RESPONSABLE, ADMIN).
"""

from app.securite.roles import exiger_roles

ANALYSTE, RESPONSABLE, ADMIN = "ANALYSTE", "RESPONSABLE", "ADMIN"

# Fonction de l'application → rôles qui y ont accès
DROITS: dict[str, frozenset[str]] = {
    "tableau_de_bord": frozenset({ANALYSTE, RESPONSABLE, ADMIN}),
    "imports": frozenset({ANALYSTE, ADMIN}),  # import, historique, rapports de qualité, export (US-09)
    "anomalies": frozenset({ANALYSTE, RESPONSABLE, ADMIN}),
    "recommandations": frozenset({ANALYSTE, RESPONSABLE, ADMIN}),
    "administration": frozenset({ADMIN}),  # comptes, seuils, règles
}


def peut(role: str, fonction: str) -> bool:
    return role in DROITS[fonction]


def exiger_droit(fonction: str):
    """Dépendance FastAPI : 401 sans jeton valide, 403 si le rôle n'a pas accès à la fonction."""
    return exiger_roles(*sorted(DROITS[fonction]))
