import { requete } from './client.js'

// Anomalies actives (US-26) classées par gravité (US-25) :
// { compteurs, anomalies, total, page, taille, nb_pages }
// criteres : gravite, indicateur, type_detection, debut, fin (AAAA-MM-JJ), region, site, cellule,
// page, taille. Les critères vides sont ignorés.
export function listerAnomalies(criteres = {}) {
  const parametres = new URLSearchParams(
    Object.entries(criteres).filter(([, valeur]) => valeur !== '' && valeur !== null && valeur !== undefined),
  ).toString()
  return requete(parametres ? `/anomalies?${parametres}` : '/anomalies')
}

// Badge du menu : { nombre }
export const nombreAnomaliesActives = () => requete('/anomalies/nombre-actives')

// Régions > sites > cellules connus, pour les listes de filtres (route du tableau de bord, US-18)
export const lireLieux = () => requete('/kpi/filtres')
