import { useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { renouvelerSession } from '../api/auth.js'
import { EVENEMENT_SESSION_TERMINEE } from '../api/client.js'
import {
  DELAI_RENOUVELLEMENT_MS,
  MESSAGE_SESSION_EXPIREE,
  derniereActivite,
  fermerSession,
  lireSession,
  noterActivite,
  ouvrirSession,
} from '../session'

const EVENEMENTS_ACTIVITE = ['pointerdown', 'keydown', 'wheel', 'touchstart']
const INTERVALLE_CONTROLE_MS = 30 * 1000

// Suit l'activité de l'utilisateur pendant qu'il est connecté :
// - 30 minutes sans activité : la session est fermée et on revient à la connexion ;
// - utilisateur actif : le jeton est renouvelé auprès de l'API (au plus toutes les 5 minutes) ;
// - l'API refuse le jeton (401) : même chose qu'une session expirée.
export default function useSuiviSession() {
  const navigate = useNavigate()
  const renouvellementEnCours = useRef(false)

  useEffect(() => {
    const terminer = () => {
      fermerSession()
      navigate('/connexion', { replace: true, state: { message: MESSAGE_SESSION_EXPIREE } })
    }

    const controler = () => {
      const session = lireSession()
      if (!session) {
        terminer()
        return
      }
      const actifDepuisEmission = derniereActivite() > session.emisLe + DELAI_RENOUVELLEMENT_MS
      if (actifDepuisEmission && !renouvellementEnCours.current) {
        renouvellementEnCours.current = true
        renouvelerSession()
          .then(ouvrirSession)
          .catch(() => {}) // un 401 déclenche EVENEMENT_SESSION_TERMINEE ; une panne réseau : on réessaie plus tard
          .finally(() => {
            renouvellementEnCours.current = false
          })
      }
    }

    let derniereNote = 0
    const surActivite = () => {
      const maintenant = Date.now()
      if (maintenant - derniereNote > 1000) {
        derniereNote = maintenant
        noterActivite(maintenant)
      }
    }

    EVENEMENTS_ACTIVITE.forEach((e) => window.addEventListener(e, surActivite, { passive: true }))
    window.addEventListener(EVENEMENT_SESSION_TERMINEE, terminer)
    const minuterie = setInterval(controler, INTERVALLE_CONTROLE_MS)
    return () => {
      EVENEMENTS_ACTIVITE.forEach((e) => window.removeEventListener(e, surActivite))
      window.removeEventListener(EVENEMENT_SESSION_TERMINEE, terminer)
      clearInterval(minuterie)
    }
  }, [navigate])
}
