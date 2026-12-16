"""Module etl : Traitement ETL et chargement dans Oracle."""

from fastapi import APIRouter

router = APIRouter(prefix="/etl", tags=["etl"])
