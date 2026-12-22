// Libellés partagés par la page des anomalies et ses filtres (US-25, US-26).

// Indicateur → [libellé, unité]
export const INDICATEURS = {
  TAUX_COUPURE: ['Taux de coupure', '%'],
  DEBIT: ['Débit moyen', 'Mbit/s'],
  LATENCE: ['Latence', 'ms'],
  DISPONIBILITE: ['Disponibilité', '%'],
  TRAFIC: ['Trafic', 'Go'],
}

export const TYPES_DETECTION = { SEUIL: 'Seuil', HISTORIQUE: 'Écart historique' }

// Filtres de la liste (gravité et page à part) : une valeur vide veut dire « pas de filtre »
export const AUCUN_FILTRE = {
  debut: '',
  fin: '',
  region: '',
  site: '',
  cellule: '',
  indicateur: '',
  type_detection: '',
}
