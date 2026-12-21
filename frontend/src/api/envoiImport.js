// Appels de l'import CSV (US-06). L'envoi d'un fichier (multipart) ne passe pas par requete()
// de client.js, qui envoie du JSON : on appelle fetch ici avec le même jeton.
import { TAILLE_MAX_MO } from '../utils/fichierCsv.js'
import { CLE_JETON, ErreurApi, EVENEMENT_SESSION_TERMINEE, requete } from './client.js'

const BASE = '/api'

// POST /imports : renvoie { id_import, statut: 'EN_COURS' }
export async function envoyerFichier(fichier) {
  const formulaire = new FormData()
  formulaire.append('fichier', fichier)
  const jeton = localStorage.getItem(CLE_JETON)
  let reponse
  try {
    reponse = await fetch(`${BASE}/imports`, {
      method: 'POST',
      headers: jeton ? { Authorization: `Bearer ${jeton}` } : {},
      body: formulaire,
    })
  } catch {
    throw new ErreurApi(0, "Le serveur ne répond pas. Vérifiez que l'API est lancée.")
  }
  if (reponse.ok) return reponse.json()
  if (reponse.status === 401 && jeton) window.dispatchEvent(new Event(EVENEMENT_SESSION_TERMINEE))
  let detail
  try {
    detail = (await reponse.json()).detail
  } catch {
    detail = undefined
  }
  const messages = {
    401: 'Vous devez être connecté.',
    403: "Vous n'avez pas les droits pour cette action.",
    413: `Le fichier dépasse la taille maximale de ${TAILLE_MAX_MO} Mo.`,
  }
  const message = typeof detail === 'string' ? detail : messages[reponse.status] || `Erreur du serveur (${reponse.status}).`
  throw new ErreurApi(reponse.status, message)
}

// GET /imports/{id}/progression : { id_import, statut, etape } (etape : lecture, nettoyage, chargement)
export const lireProgression = (idImport) => requete(`/imports/${idImport}/progression`)
