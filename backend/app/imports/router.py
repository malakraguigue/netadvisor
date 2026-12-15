"""Module imports : Import des fichiers CSV (US-06)."""

from fastapi import APIRouter

router = APIRouter(prefix="/imports", tags=["imports"])
