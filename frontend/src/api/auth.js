import { requete } from './client.js'

// POST /auth/login : renvoie { jeton, expire_dans, utilisateur }
export const seConnecter = (nomUtilisateur, motDePasse) =>
  requete('/auth/login', { methode: 'POST', corps: { nom_utilisateur: nomUtilisateur, mot_de_passe: motDePasse } })

// POST /auth/renouveler : nouveau jeton tant que l'utilisateur est actif
export const renouvelerSession = () => requete('/auth/renouveler', { methode: 'POST' })
