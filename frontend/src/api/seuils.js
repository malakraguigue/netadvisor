import { requete } from './client.js'

// Seuils d'alerte et paramètres de détection (US-22), réservés à l'administrateur
export const listerSeuils = () => requete('/seuils')

export const creerSeuil = (seuil) => requete('/seuils', { methode: 'POST', corps: seuil })

// champs : parmi operateur, valeur, gravite, actif
export const modifierSeuil = (idSeuil, champs) => requete(`/seuils/${idSeuil}`, { methode: 'PATCH', corps: champs })

export const listerParametres = () => requete('/parametres-detection')

export const modifierParametre = (code, valeur) =>
  requete(`/parametres-detection/${code}`, { methode: 'PATCH', corps: { valeur } })
