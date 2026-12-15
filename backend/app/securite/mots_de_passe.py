"""Règle de robustesse et hachage des mots de passe (bcrypt, comme le compte admin de départ)."""
import re

import bcrypt

LONGUEUR_MIN = 8
# bcrypt ne prend en compte que les 72 premiers octets : au-delà, on refuse plutôt que tronquer
LONGUEUR_MAX_OCTETS = 72


def regles_non_respectees(mot_de_passe: str) -> list[str]:
    """Renvoie les règles que le mot de passe ne respecte pas (liste vide : mot de passe accepté)."""
    manquantes = []
    if len(mot_de_passe) < LONGUEUR_MIN:
        manquantes.append(f"au moins {LONGUEUR_MIN} caractères")
    if not re.search(r"[A-Z]", mot_de_passe):
        manquantes.append("une majuscule")
    if not re.search(r"[a-z]", mot_de_passe):
        manquantes.append("une minuscule")
    if not re.search(r"\d", mot_de_passe):
        manquantes.append("un chiffre")
    if len(mot_de_passe.encode("utf-8")) > LONGUEUR_MAX_OCTETS:
        manquantes.append(f"au plus {LONGUEUR_MAX_OCTETS} caractères")
    return manquantes


def hacher(mot_de_passe: str) -> str:
    """Empreinte bcrypt (sel aléatoire inclus) à stocker dans UTILISATEUR.MOT_DE_PASSE_HASH."""
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def verifier(mot_de_passe: str, empreinte: str) -> bool:
    """Vrai si le mot de passe correspond à l'empreinte (servira aussi pour la connexion, US-01)."""
    return bcrypt.checkpw(mot_de_passe.encode("utf-8"), empreinte.encode("ascii"))
