"""Modifier ou désactiver un compte (US-04), réservé à l'administrateur.

PATCH /utilisateurs/{id} change le nom complet, le rôle ou l'état (actif / désactivé). L'identifiant
ne change pas. Un compte n'est jamais supprimé : il est désactivé, et peut être réactivé.

Garde-fous : un administrateur ne peut ni désactiver son propre compte ni se retirer le rôle
d'administrateur, et il reste toujours au moins un administrateur actif.

Effet sur une session ouverte : un compte désactivé ne peut plus se connecter, et sa session se
ferme au prochain renouvellement du jeton (POST /auth/renouveler relit le compte en base). Un
changement de rôle s'applique de la même façon au prochain renouvellement.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator, model_validator
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.securite.dependances import exiger_admin
from app.utilisateurs import depot_modification as depot
from app.utilisateurs.schemas import ROLES, Utilisateur

MESSAGE_INTROUVABLE = "Ce compte n'existe pas."
MESSAGE_SOI_MEME_DESACTIVE = "Vous ne pouvez pas désactiver votre propre compte."
MESSAGE_SOI_MEME_ROLE = "Vous ne pouvez pas retirer votre propre rôle d'administrateur."
MESSAGE_DERNIER_ADMIN = "Il doit rester au moins un administrateur actif."

router = APIRouter(
    prefix="/utilisateurs", tags=["utilisateurs"], dependencies=[Depends(exiger_admin)]
)


class ModificationCompte(BaseModel):
    """Champs à changer ; ceux qui sont absents gardent leur valeur."""

    nom_complet: str | None = None
    role: str | None = None
    actif: bool | None = None

    @field_validator("nom_complet")
    @classmethod
    def verifier_nom_complet(cls, valeur: str | None) -> str | None:
        if valeur is None:
            return None
        valeur = " ".join(valeur.split())
        if not valeur:
            raise ValueError("Le nom est obligatoire.")
        if len(valeur) > 100:
            raise ValueError("Le nom ne doit pas dépasser 100 caractères.")
        return valeur

    @field_validator("role")
    @classmethod
    def verifier_role(cls, valeur: str | None) -> str | None:
        if valeur is None:
            return None
        valeur = valeur.strip().upper()
        if valeur not in ROLES:
            raise ValueError("Rôle inconnu : choisir ANALYSTE, RESPONSABLE ou ADMIN.")
        return valeur

    @model_validator(mode="after")
    def au_moins_un_champ(self) -> ModificationCompte:
        if self.nom_complet is None and self.role is None and self.actif is None:
            raise ValueError("Indiquer au moins un changement : nom complet, rôle ou état.")
        return self


def _refus(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)


def _action(avant: dict, apres: dict) -> str:
    if avant["actif"] and not apres["actif"]:
        return "COMPTE_DESACTIVE"
    if not avant["actif"] and apres["actif"]:
        return "COMPTE_REACTIVE"
    return "COMPTE_MODIFIE"


@router.patch("/{id_utilisateur}", response_model=Utilisateur)
def modifier_compte(
    id_utilisateur: int,
    donnees: ModificationCompte,
    admin: dict = Depends(exiger_admin),
    moteur: Engine = Depends(get_moteur),
) -> dict:
    """Modifie, désactive ou réactive un compte, et trace le changement dans le journal d'audit."""
    with moteur.begin() as connexion:
        compte = depot.trouver(connexion, id_utilisateur)
        if compte is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=MESSAGE_INTROUVABLE)

        avant = {
            "nom_complet": compte["nom_complet"],
            "role": compte["role"],
            "actif": bool(compte["actif"]),
        }
        apres = {**avant, **donnees.model_dump(exclude_none=True)}
        if apres == avant:
            return compte

        if id_utilisateur == admin["id_utilisateur"]:
            if not apres["actif"]:
                raise _refus(MESSAGE_SOI_MEME_DESACTIVE)
            if apres["role"] != "ADMIN":
                raise _refus(MESSAGE_SOI_MEME_ROLE)

        etait_admin_actif = avant["role"] == "ADMIN" and avant["actif"]
        reste_admin_actif = apres["role"] == "ADMIN" and apres["actif"]
        perd_les_droits_admin = etait_admin_actif and not reste_admin_actif
        if perd_les_droits_admin and len(depot.admins_actifs(connexion)) <= 1:
            raise _refus(MESSAGE_DERNIER_ADMIN)

        try:
            depot.mettre_a_jour(
                connexion, id_utilisateur, apres["nom_complet"], apres["role"], apres["actif"]
            )
        except depot.RoleInconnu:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Rôle inconnu."
            ) from None
        depot.journaliser(
            connexion, admin["id_utilisateur"], _action(avant, apres), id_utilisateur, avant, apres
        )
        return depot.trouver(connexion, id_utilisateur)
