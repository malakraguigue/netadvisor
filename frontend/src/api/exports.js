// Export des données traitées (US-09)
import { requete, telecharger } from './client.js'

// { regions: [nom], sites: [{ code, region }], cellules: [{ code, site }] }
export const lireValeursDesFiltres = () => requete('/exports/filtres')

// Télécharge le CSV des mesures filtrées. Les filtres vides sont ignorés.
// Résultat vide (404) ou plus de 100 000 lignes (422) : ErreurApi avec le message de l'API.
export function exporterDonnees(filtres) {
  const parametres = new URLSearchParams(Object.entries(filtres).filter(([, valeur]) => valeur))
  const requeteFiltres = parametres.toString()
  return telecharger(`/exports/donnees.csv${requeteFiltres ? `?${requeteFiltres}` : ''}`, 'netadvisor_donnees.csv')
}
