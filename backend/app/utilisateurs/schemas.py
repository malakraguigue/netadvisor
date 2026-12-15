"""Données échangées par les routes /utilisateurs, avec des messages d'erreur en français."""
import re
from datetime import datetime

from pydantic import BaseModel, field_validator

from app.securite.mots_de_passe import regles_non_respectees

ROLES = ("ANALYSTE", "RESPONSABLE", "ADMIN")
# Lettres sans accent, chiffres, point, tiret et tiret bas ; 3 à 50 caractères (VARCHAR2(50))
FORMAT_IDENTIFIANT = re.compile(r"^[A-Za-z0-9._-]{3,50}$")


class NouvelUtilisateur(BaseModel):
    nom_complet: str
    nom_utilisateur: str
    mot_de_passe: str
    role: str

    @field_validator("nom_complet")
    @classmethod
    def verifier_nom_complet(cls, valeur: str) -> str:
        valeur = " ".join(valeur.split())
        if not valeur:
            raise ValueError("Le nom est obligatoire.")
        if len(valeur) > 100:
            raise ValueError("Le nom ne doit pas dépasser 100 caractères.")
        return valeur

    @field_validator("nom_utilisateur")
    @classmethod
    def verifier_identifiant(cls, valeur: str) -> str:
        valeur = valeur.strip()
        if not FORMAT_IDENTIFIANT.match(valeur):
            raise ValueError(
                "L'identifiant doit faire de 3 à 50 caractères : lettres sans accent, chiffres, « . », « - » ou « _ »."
            )
        return valeur

    @field_validator("mot_de_passe")
    @classmethod
    def verifier_mot_de_passe(cls, valeur: str) -> str:
        manquantes = regles_non_respectees(valeur)
        if manquantes:
            raise ValueError("Le mot de passe doit contenir " + ", ".join(manquantes) + ".")
        return valeur

    @field_validator("role")
    @classmethod
    def verifier_role(cls, valeur: str) -> str:
        valeur = valeur.strip().upper()
        if valeur not in ROLES:
            raise ValueError("Rôle inconnu : choisir ANALYSTE, RESPONSABLE ou ADMIN.")
        return valeur


class Utilisateur(BaseModel):
    """Compte tel qu'il est renvoyé par l'API : jamais de mot de passe ni d'empreinte."""

    id_utilisateur: int
    nom_utilisateur: str
    nom_complet: str
    role: str
    actif: bool
    date_creation: datetime
    derniere_connexion: datetime | None = None
