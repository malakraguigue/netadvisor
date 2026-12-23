import { requete } from './client.js'

export const listerRecommandations = () =>
  requete('/recommandations')

export const genererRecommandations = () =>
  requete('/recommandations/generer', {
    methode: 'POST'
  })

export const modifierStatut = (id, statut) =>
  requete(`/recommandations/${id}/statut`, {
    methode: 'PATCH',
    corps: { statut }
  })