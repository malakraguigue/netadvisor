import { requete } from './client.js'

// PATCH /utilisateurs/{id} (US-04) : champs à changer parmi nom_complet, role et actif.
// Renvoie le compte mis à jour.
export const modifierCompte = (idUtilisateur, champs) =>
  requete(`/utilisateurs/${idUtilisateur}`, { methode: 'PATCH', corps: champs })
