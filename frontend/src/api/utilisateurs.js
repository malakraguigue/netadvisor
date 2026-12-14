import { requete } from './client.js'

export const listerUtilisateurs = () => requete('/utilisateurs')

export const creerUtilisateur = (donnees) => requete('/utilisateurs', { methode: 'POST', corps: donnees })
