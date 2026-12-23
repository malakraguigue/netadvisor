// KPI du tableau de bord (US-17, US-19), dans l'ordre d'affichage. cle : nom renvoyé par l'API
// (/kpi/resume, /kpi/evolution) ; les unités viennent aussi de l'API (RG-KPI-02).
export const KPI_TABLEAU_DE_BORD = [
  { cle: 'trafic_total', libelle: 'Trafic', calcul: 'Total sur la période', couleur: 'var(--c1)' },
  { cle: 'taux_coupure_moyen', libelle: 'Taux de coupure d’appels', calcul: 'Moyenne sur la période', couleur: 'var(--c3)' },
  { cle: 'debit_moyen', libelle: 'Débit moyen', calcul: 'Moyenne sur la période', couleur: 'var(--c2)' },
  { cle: 'latence_moyenne', libelle: 'Latence moyenne', calcul: 'Moyenne sur la période', couleur: 'var(--c1)' },
  { cle: 'disponibilite_moyenne', libelle: 'Disponibilité', calcul: 'Moyenne sur la période', couleur: 'var(--c2)' },
]

// Nombre à la française, 2 décimales au plus : 1 234,5
export const nombre = (valeur) => Number(valeur).toLocaleString('fr-FR', { maximumFractionDigits: 2 })
