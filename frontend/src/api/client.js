// Appels à l'API NetAdvisor. En développement, Vite redirige /api vers http://localhost:8000.
const BASE = '/api'

// Jeton JWT reçu de POST /auth/login (US-01), enregistré par src/session.js.
export const CLE_JETON = 'netadvisor_jeton'

// Émis quand l'API refuse le jeton (expiré, falsifié, compte désactivé) : l'application
// ferme alors la session et renvoie vers la page de connexion.
export const EVENEMENT_SESSION_TERMINEE = 'netadvisor:session-terminee'

export class ErreurApi extends Error {
  constructor(statut, message, champs = {}) {
    super(message)
    this.statut = statut
    this.champs = champs // erreurs par champ du formulaire : { nom_utilisateur: '...' }
  }
}

function entetes(supplementaires = {}) {
  const jeton = localStorage.getItem(CLE_JETON)
  return jeton ? { ...supplementaires, Authorization: `Bearer ${jeton}` } : supplementaires
}

// Transforme la réponse d'erreur de FastAPI en message lisible (et en erreurs par champ pour les 422)
async function erreurDepuisReponse(reponse) {
  let detail
  try {
    detail = (await reponse.json()).detail
  } catch {
    detail = undefined
  }
  if (Array.isArray(detail)) {
    const champs = {}
    for (const erreur of detail) {
      const champ = erreur.loc?.[erreur.loc.length - 1]
      champs[champ] = String(erreur.msg).replace(/^Value error, /, '')
    }
    return new ErreurApi(reponse.status, 'Certaines informations sont invalides.', champs)
  }
  const messages = {
    401: 'Vous devez être connecté.',
    403: "Vous n'avez pas les droits pour cette action.",
    404: 'Élément introuvable.',
  }
  return new ErreurApi(reponse.status, detail || messages[reponse.status] || `Erreur du serveur (${reponse.status}).`)
}

export async function requete(chemin, { methode = 'GET', corps } = {}) {
  let reponse
  try {
    reponse = await fetch(BASE + chemin, {
      method: methode,
      headers: entetes(corps ? { 'Content-Type': 'application/json' } : {}),
      body: corps ? JSON.stringify(corps) : undefined,
    })
  } catch {
    throw new ErreurApi(0, "Le serveur ne répond pas. Vérifiez que l'API est lancée.")
  }
  if (reponse.status === 401 && localStorage.getItem(CLE_JETON)) {
    window.dispatchEvent(new Event(EVENEMENT_SESSION_TERMINEE))
  }
  if (!reponse.ok) throw await erreurDepuisReponse(reponse)
  return reponse.status === 204 ? null : reponse.json()
}

// Télécharge un fichier renvoyé par l'API (avec le jeton, ce qu'un simple lien ne permet pas)
export async function telecharger(chemin, nomParDefaut) {
  let reponse
  try {
    reponse = await fetch(BASE + chemin, { headers: entetes() })
  } catch {
    throw new ErreurApi(0, "Le serveur ne répond pas. Vérifiez que l'API est lancée.")
  }
  if (!reponse.ok) throw await erreurDepuisReponse(reponse)
  const disposition = reponse.headers.get('Content-Disposition') || ''
  const nom = /filename="?([^";]+)"?/.exec(disposition)?.[1] || nomParDefaut
  const url = URL.createObjectURL(await reponse.blob())
  const lien = document.createElement('a')
  lien.href = url
  lien.download = nom
  document.body.appendChild(lien)
  lien.click()
  lien.remove()
  URL.revokeObjectURL(url)
}
