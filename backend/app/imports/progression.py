"""Étape en cours de chaque import lancé par cette API (US-06), gardée en mémoire.

La base ne connaît que le statut (EN_COURS, REUSSI...) ; l'étape (lecture, nettoyage,
chargement) sert seulement à afficher la progression pendant le traitement.
"""

from threading import Lock

_etapes: dict[int, str] = {}
_verrou = Lock()


def signaler(id_import: int, etape: str) -> None:
    with _verrou:
        _etapes[id_import] = etape


def terminer(id_import: int) -> None:
    with _verrou:
        _etapes.pop(id_import, None)


def etape(id_import: int) -> str | None:
    with _verrou:
        return _etapes.get(id_import)
