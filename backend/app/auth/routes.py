"""Module auth : Authentification JWT (US-01, US-02)."""

from fastapi import APIRouter

router = APIRouter(prefix="/auth", tags=["auth"])
