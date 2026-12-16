// Session de l'utilisateur connecté (US-01) : jeton JWT, compte et date de dernière activité,
// gardés dans localStorage pour survivre à un rechargement de la page.
import { CLE_JETON } from './api/client.js'

export const CLE_UTILISATEUR = 'netadvisor_utilisateur'
export const CLE_ACTIVITE = 'netadvisor_activite'

// Session fermée après 30 minutes sans activité (même durée que le jeton côté API)
export const DUREE_INACTIVITE_MS = 30 * 60 * 1000
// Le jeton est renouvelé au plus toutes les 5 minutes, et seulement si l'utilisateur est actif
export const DELAI_RENOUVELLEMENT_MS = 5 * 60 * 1000

export const MESSAGE_SESSION_EXPIREE = 'Votre session a expiré après 30 minutes d’inactivité. Reconnectez-vous.'

// Lit le contenu du jeton (sans vérifier la signature : c'est le rôle de l'API)
export function contenuJeton(jeton) {
  try {
    const partie = jeton.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    return JSON.parse(atob(partie))
  } catch {
    return null
  }
}

export function ouvrirSession({ jeton, utilisateur }) {
  localStorage.setItem(CLE_JETON, jeton)
  localStorage.setItem(CLE_UTILISATEUR, JSON.stringify(utilisateur))
  noterActivite()
}

export function fermerSession() {
  localStorage.removeItem(CLE_JETON)
  localStorage.removeItem(CLE_UTILISATEUR)
  localStorage.removeItem(CLE_ACTIVITE)
}

export function noterActivite(maintenant = Date.now()) {
  localStorage.setItem(CLE_ACTIVITE, String(maintenant))
}

export const derniereActivite = () => Number(localStorage.getItem(CLE_ACTIVITE)) || 0

// Session valide : jeton présent et non expiré, activité depuis moins de 30 minutes.
// Renvoie { jeton, utilisateur, emisLe } ou null (et nettoie une session périmée).
export function lireSession(maintenant = Date.now()) {
  const jeton = localStorage.getItem(CLE_JETON)
  let utilisateur
  try {
    utilisateur = JSON.parse(localStorage.getItem(CLE_UTILISATEUR))
  } catch {
    utilisateur = null
  }
  const contenu = jeton && contenuJeton(jeton)
  const valide =
    contenu &&
    utilisateur &&
    contenu.exp * 1000 > maintenant &&
    maintenant - derniereActivite() < DUREE_INACTIVITE_MS
  if (!valide) {
    if (jeton || utilisateur) fermerSession()
    return null
  }
  return { jeton, utilisateur, emisLe: (contenu.iat ?? 0) * 1000 }
}
