"""Matrice des droits par rôle (US-02).

Conforme à la matrice des droits des règles de gestion. Pour l'adapter, il suffit de modifier
DROITS (et la même table côté front : frontend/src/droits.js).

Codes des rôles : ceux de la table ROLE (ANALYSTE, RESPONSABLE, ADMIN).
"""

from app.securite.roles import exiger_roles

ANALYSTE, RESPONSABLE, ADMIN = "ANALYSTE", "RESPONSABLE", "ADMIN"

# Fonction de l'application → rôles qui y ont accès
DROITS: dict[str, frozenset[str]] = {
    "tableau_de_bord": frozenset({ANALYSTE, RESPONSABLE, ADMIN}),
    "imports": frozenset({ANALYSTE, ADMIN}),  # import d'un fichier et export des données (US-09)
    # historique des imports et rapports de qualité, en lecture
    "historique_imports": frozenset({ANALYSTE, RESPONSABLE, ADMIN}),
    "anomalies": frozenset({ANALYSTE, RESPONSABLE, ADMIN}),
    "recommandations": frozenset({ANALYSTE, RESPONSABLE, ADMIN}),
    "administration": frozenset({ADMIN}),  # comptes, seuils, règles
}


def peut(role: str, fonction: str) -> bool:
    return role in DROITS[fonction]


def exiger_droit(fonction: str):
    """Dépendance FastAPI : 401 sans jeton valide, 403 si le rôle n'a pas accès à la fonction."""
    return exiger_roles(*sorted(DROITS[fonction]))
