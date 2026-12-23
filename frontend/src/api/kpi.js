// Tableau de bord : KPI principaux (US-17), filtres (US-18) et évolution (US-19).
// Les listes des filtres (/kpi/filtres) sont lues par lireLieux, dans api/anomalies.js.
import { requete } from './client.js'

// filtres : { debut, fin (AAAA-MM-JJ), region, site, cellule }. Les filtres vides sont ignorés.
function avecFiltres(chemin, filtres = {}) {
  const parametres = new URLSearchParams(Object.entries(filtres).filter(([, valeur]) => valeur)).toString()
  return parametres ? `${chemin}?${parametres}` : chemin
}

// { nb_mesures, trafic_total, taux_coupure_moyen, debit_moyen, latence_moyenne,
//   disponibilite_moyenne, score_qos_moyen, premiere_mesure, derniere_mesure, base_vide, unites }
export const lireResume = (filtres) => requete(avecFiltres('/kpi/resume', filtres))

// { granularite: 'heure' | 'jour', unites, points: [{ instant, trafic_total, ... }] }
export const lireEvolution = (filtres) => requete(avecFiltres('/kpi/evolution', filtres))
