"""Configurer les seuils d'alerte (US-22), réservé à l'administrateur.

- GET /seuils, POST /seuils, PATCH /seuils/{id_seuil} : seuils de la détection par seuil
  (valeur, sens, gravité, actif). Un seuil n'est jamais supprimé : il est désactivé.
- GET /parametres-detection, PATCH /parametres-detection/{code} : paramètres de la détection par
  écart à l'historique (baisse du débit, multiplicateur du taux de coupure, jours d'historique).

Les nouvelles valeurs servent aux prochaines détections ; les anomalies déjà enregistrées ne
changent pas. Chaque changement est tracé dans JOURNAL_AUDIT.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator, model_validator
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.securite.dependances import utilisateur_courant
from app.securite.matrice import exiger_droit
from app.seuils import depot
from app.seuils.regles import (
    GRAVITES,
    INDICATEURS,
    OPERATEURS,
    PARAMETRES,
    erreur_coherence,
    erreur_parametre,
    erreur_valeur,
)

MESSAGE_SEUIL_INTROUVABLE = "Ce seuil n'existe pas."
MESSAGE_PARAMETRE_INTROUVABLE = "Ce paramètre n'existe pas."

router = APIRouter(tags=["seuils"], dependencies=[Depends(exiger_droit("administration"))])


def _majuscules(valeur: str | None, permises: tuple, nom: str) -> str | None:
    if valeur is None:
        return None
    valeur = valeur.strip().upper()
    if valeur not in permises:
        raise ValueError(f"{nom} inconnu : choisir parmi {', '.join(permises)}.")
    return valeur


class Seuil(BaseModel):
    id_seuil: int
    indicateur: str
    operateur: str
    valeur: float
    gravite: str
    actif: bool


class NouveauSeuil(BaseModel):
    indicateur: str
    operateur: str
    valeur: float
    gravite: str

    @field_validator("indicateur")
    @classmethod
    def verifier_indicateur(cls, valeur: str) -> str:
        return _majuscules(valeur, tuple(INDICATEURS), "Indicateur")

    @field_validator("operateur")
    @classmethod
    def verifier_operateur(cls, valeur: str) -> str:
        return _majuscules(valeur, OPERATEURS, "Opérateur")

    @field_validator("gravite")
    @classmethod
    def verifier_gravite(cls, valeur: str) -> str:
        return _majuscules(valeur, GRAVITES, "Gravité")


class ModificationSeuil(BaseModel):
    """Champs à changer ; ceux qui sont absents gardent leur valeur. L'indicateur ne change pas."""

    operateur: str | None = None
    valeur: float | None = None
    gravite: str | None = None
    actif: bool | None = None

    @field_validator("operateur")
    @classmethod
    def verifier_operateur(cls, valeur: str | None) -> str | None:
        return _majuscules(valeur, OPERATEURS, "Opérateur")

    @field_validator("gravite")
    @classmethod
    def verifier_gravite(cls, valeur: str | None) -> str | None:
        return _majuscules(valeur, GRAVITES, "Gravité")

    @model_validator(mode="after")
    def au_moins_un_champ(self) -> ModificationSeuil:
        if all(v is None for v in (self.operateur, self.valeur, self.gravite, self.actif)):
            raise ValueError(
                "Indiquer au moins un changement : opérateur, valeur, gravité ou état."
            )
        return self


class Parametre(BaseModel):
    code: str
    libelle: str
    valeur: float
    date_maj: datetime


class ModificationParametre(BaseModel):
    valeur: float


def _contenu(seuil: dict) -> dict:
    """Ce qui est comparé et tracé dans le journal (sans l'identifiant)."""
    return {k: seuil[k] for k in ("indicateur", "operateur", "valeur", "gravite", "actif")}


def _verifier(seuil: dict, autres_seuils: list[dict]) -> None:
    """422 si le seuil est invalide seul, 409 s'il ne va pas avec les autres seuils actifs."""
    erreur = erreur_valeur(seuil["indicateur"], seuil["operateur"], seuil["valeur"])
    if erreur:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=erreur)
    if seuil["actif"]:
        actifs = [s for s in autres_seuils if s["actif"]] + [seuil]
        erreur = erreur_coherence(actifs)
        if erreur:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=erreur)


@router.get("/seuils", response_model=list[Seuil])
def lister_seuils(moteur: Engine = Depends(get_moteur)) -> list[dict]:
    with moteur.connect() as connexion:
        return depot.lister_seuils(connexion)


@router.post("/seuils", response_model=Seuil, status_code=status.HTTP_201_CREATED)
def creer_seuil(
    donnees: NouveauSeuil,
    admin: dict = Depends(utilisateur_courant),
    moteur: Engine = Depends(get_moteur),
) -> dict:
    seuil = {**donnees.model_dump(), "valeur": round(donnees.valeur, 2), "actif": True}
    with moteur.begin() as connexion:
        _verifier(seuil, depot.seuils_de_l_indicateur(connexion, seuil["indicateur"]))
        id_seuil = depot.creer_seuil(connexion, seuil)
        depot.journaliser(
            connexion, admin["id_utilisateur"], "SEUIL_CREE", "SEUIL", id_seuil, None, seuil
        )
        return depot.trouver_seuil(connexion, id_seuil)


@router.patch("/seuils/{id_seuil}", response_model=Seuil)
def modifier_seuil(
    id_seuil: int,
    donnees: ModificationSeuil,
    admin: dict = Depends(utilisateur_courant),
    moteur: Engine = Depends(get_moteur),
) -> dict:
    with moteur.begin() as connexion:
        actuel = depot.trouver_seuil(connexion, id_seuil)
        if actuel is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=MESSAGE_SEUIL_INTROUVABLE
            )
        seuils = depot.seuils_de_l_indicateur(connexion, actuel["indicateur"])
        avant = _contenu(actuel)
        changements = donnees.model_dump(exclude_none=True)
        if "valeur" in changements:
            changements["valeur"] = round(changements["valeur"], 2)
        apres = {**avant, **changements}
        if apres == avant:
            return actuel

        _verifier(apres, [s for s in seuils if s["id_seuil"] != id_seuil])
        depot.mettre_a_jour_seuil(connexion, id_seuil, apres)
        if avant["actif"] and not apres["actif"]:
            action = "SEUIL_DESACTIVE"
        elif not avant["actif"] and apres["actif"]:
            action = "SEUIL_REACTIVE"
        else:
            action = "SEUIL_MODIFIE"
        depot.journaliser(
            connexion, admin["id_utilisateur"], action, "SEUIL", id_seuil, avant, apres
        )
        return depot.trouver_seuil(connexion, id_seuil)


@router.get("/parametres-detection", response_model=list[Parametre])
def lister_parametres(moteur: Engine = Depends(get_moteur)) -> list[dict]:
    with moteur.connect() as connexion:
        return depot.lister_parametres(connexion)


@router.patch("/parametres-detection/{code}", response_model=Parametre)
def modifier_parametre(
    code: str,
    donnees: ModificationParametre,
    admin: dict = Depends(utilisateur_courant),
    moteur: Engine = Depends(get_moteur),
) -> dict:
    code = code.upper()
    with moteur.begin() as connexion:
        actuel = depot.trouver_parametre(connexion, code) if code in PARAMETRES else None
        if actuel is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=MESSAGE_PARAMETRE_INTROUVABLE
            )
        erreur = erreur_parametre(code, donnees.valeur)
        if erreur:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=erreur)
        valeur = round(donnees.valeur, 2)
        if valeur == actuel["valeur"]:
            return actuel
        depot.mettre_a_jour_parametre(connexion, code, valeur)
        depot.journaliser(
            connexion,
            admin["id_utilisateur"],
            "PARAMETRE_MODIFIE",
            "PARAMETRE_DETECTION",
            None,
            {"code": code, "valeur": actuel["valeur"]},
            {"code": code, "valeur": valeur},
        )
        return depot.trouver_parametre(connexion, code)
