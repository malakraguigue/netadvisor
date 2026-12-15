// DONNÉES DE DÉMONSTRATION reprises du prototype.
// Chaque story remplacera ces constantes par les appels à l'API (services/api.js).

export const gravites = {
  Critique: ['var(--rose-bg)', 'var(--rose)'],
  Moyenne: ['var(--violet-bg)', 'var(--violet)'],
  Faible: ['var(--blue-bg)', 'var(--blue)'],
}

export const anomalies = [
  { id: 'A-1042', sev: 'Critique', cell: 'TNG-0412-A', site: 'Tanger Médina', kpi: 'Taux de coupure', val: '4,7 %', ref: 'Seuil 2 %', type: 'Seuil', date: '05/12 08:00', cause: 'Saturation de la cellule aux heures de pointe : le trafic voix dépasse la capacité des canaux.', action: 'Prévoir une extension de capacité (ajout de porteuse) et rééquilibrer le trafic vers TNG-0412-B.' },
  { id: 'A-1041', sev: 'Critique', cell: 'TNG-0412-A', site: 'Tanger Médina', kpi: 'Disponibilité', val: '98,1 %', ref: 'Seuil 98,5 %', type: 'Seuil', date: '05/12 08:00', cause: 'Coupures répétées de l’alimentation ou du lien de transmission du site.', action: 'Envoyer une équipe terrain vérifier l’alimentation et le lien de transmission du site.' },
  { id: 'A-1039', sev: 'Critique', cell: 'TNG-0388-C', site: 'Tanger Malabata', kpi: 'Trafic', val: '+62 %', ref: 'Moyenne des 4 dernières semaines', type: 'Écart historique', date: '04/12 08:00', cause: 'Pic de trafic inhabituel, probablement lié à un événement local.', action: 'Surveiller la cellule 48 h et activer le partage de charge avec les cellules voisines.' },
  { id: 'A-1036', sev: 'Moyenne', cell: 'TET-0105-B', site: 'Tétouan Centre', kpi: 'Débit moyen', val: '29,1 Mb/s', ref: '−24 % vs historique', type: 'Écart historique', date: '04/12 08:00', cause: 'Dégradation radio : interférences ou inclinaison d’antenne mal réglée.', action: 'Lancer un audit radio et vérifier l’inclinaison de l’antenne.' },
  { id: 'A-1033', sev: 'Moyenne', cell: 'CAS-1520-A', site: 'Casa Maârif', kpi: 'Latence', val: '78 ms', ref: 'Seuil 60 ms', type: 'Seuil', date: '03/12 08:00', cause: 'Congestion du lien de collecte vers le cœur de réseau.', action: 'Augmenter la capacité du lien de collecte du site.' },
  { id: 'A-1030', sev: 'Faible', cell: 'RBT-0730-B', site: 'Rabat Agdal', kpi: 'Taux de coupure', val: '2,2 %', ref: 'Seuil 2 %', type: 'Seuil', date: '03/12 08:00', cause: 'Léger dépassement, sans tendance à la hausse.', action: 'Aucune action immédiate : surveiller l’évolution sur 7 jours.' },
]

export const periodes = {
  '24h': { bouton: '24 h', label: '24 dernières heures', xl: ['00h', '04h', '08h', '12h', '16h', '20h', '24h'], net: [2.1, 1.9, 2.0, 2.5, 2.6, 2.4, 2.3], reg: [2.6, 2.4, 2.5, 3.0, 2.9, 2.8, 2.7], k: ['6,1 To', '2,3 %', '37,9 Mb/s', '48 ms', '99,1 %'], d: ['+0,8 % vs veille', 'Au-dessus du seuil de 2 %', '−0,4 % vs veille', '+2 ms vs veille', 'Objectif 99 % atteint'], alerte: true },
  '7j': { bouton: '7 jours', label: '7 derniers jours', xl: ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'], net: [1.6, 1.65, 1.7, 1.85, 2.2, 2.35, 2.4], reg: [1.7, 1.8, 1.9, 2.1, 2.6, 2.8, 3.0], k: ['42,6 To', '2,4 %', '38,4 Mb/s', '46 ms', '99,2 %'], d: ['+3,1 % vs semaine passée', 'Au-dessus du seuil de 2 %', '−1,2 % vs semaine passée', 'Stable', 'Objectif 99 % atteint'], alerte: true },
  '30j': { bouton: '30 jours', label: '30 derniers jours', xl: ['S1', '', 'S2', '', 'S3', '', 'S4'], net: [1.5, 1.6, 1.55, 1.7, 1.75, 1.85, 1.9], reg: [1.6, 1.7, 1.75, 1.9, 2.1, 2.2, 2.3], k: ['176,8 To', '1,9 %', '39,6 Mb/s', '45 ms', '99,4 %'], d: ['+5,4 % vs mois passé', 'Sous le seuil, en hausse', '+0,8 % vs mois passé', 'Stable', 'Objectif 99 % atteint'], alerte: false },
}

export const libellesKpi = ['Trafic données', 'Taux de coupure d’appels', 'Débit moyen', 'Latence moyenne', 'Disponibilité']

export const cellulesFaibles = [
  { cell: 'TNG-0412-A', site: 'Tanger Médina', region: 'Tanger-Tétouan', coupure: '4,7 %', alerte: true, debit: '21,3 Mb/s', dispo: '98,1 %', anomalies: '2 critiques', sev: 'Critique' },
  { cell: 'TNG-0388-C', site: 'Tanger Malabata', region: 'Tanger-Tétouan', coupure: '3,9 %', alerte: true, debit: '24,8 Mb/s', dispo: '98,6 %', anomalies: '1 critique', sev: 'Critique' },
  { cell: 'TET-0105-B', site: 'Tétouan Centre', region: 'Tanger-Tétouan', coupure: '2,8 %', alerte: false, debit: '29,1 Mb/s', dispo: '99,0 %', anomalies: '1 moyenne', sev: 'Moyenne' },
  { cell: 'CAS-1520-A', site: 'Casa Maârif', region: 'Casablanca-Settat', coupure: '2,5 %', alerte: false, debit: '33,7 Mb/s', dispo: '99,3 %', anomalies: '1 moyenne', sev: 'Moyenne' },
  { cell: 'RBT-0730-B', site: 'Rabat Agdal', region: 'Rabat-Salé-Kénitra', coupure: '2,2 %', alerte: false, debit: '35,0 Mb/s', dispo: '99,4 %', anomalies: '1 faible', sev: 'Faible' },
]

export const colonnesCsv = ['date', 'cellule', 'site', 'region', 'trafic', 'taux_coupure', 'debit', 'latence', 'disponibilite']

export const historiqueImports = [
  { date: '04/12/2026 08:00', fichier: 'kpi_reseau_2026-12-04.csv', lignes: '48 020', statut: 'Réussi', sev: 'Faible' },
  { date: '03/12/2026 16:42', fichier: 'export_oss_brut.csv', lignes: '0', statut: 'Refusé : colonnes manquantes', sev: 'Moyenne' },
  { date: '03/12/2026 08:00', fichier: 'kpi_reseau_2026-12-03.csv', lignes: '0', statut: 'Échec : rien modifié', sev: 'Critique' },
  { date: '02/12/2026 08:00', fichier: 'kpi_reseau_2026-12-02.csv', lignes: '47 712', statut: 'Réussi', sev: 'Faible' },
]

export const statutsInitiaux = { 'A-1042': 'todo', 'A-1041': 'doing', 'A-1039': 'todo', 'A-1036': 'doing', 'A-1033': 'done', 'A-1030': 'todo' }

export const utilisateurs = [
  { nom: 'Salma Idrissi', identifiant: 'salma.idrissi', role: 'Analyste réseau', sev: 'Faible', actif: true, connexion: '05/12/2026 08:02' },
  { nom: 'Youssef Amrani', identifiant: 'youssef.amrani', role: 'Responsable technique', sev: 'Moyenne', actif: true, connexion: '04/12/2026 17:40' },
  { nom: 'Nadia Berrada', identifiant: 'nadia.berrada', role: 'Administrateur', sev: 'Critique', actif: true, connexion: '05/12/2026 07:55', protege: true },
  { nom: 'Omar Tazi', identifiant: 'omar.tazi', role: 'Analyste réseau', sev: 'Faible', actif: false, connexion: '12/11/2026 10:21' },
]

export const seuils = [
  { kpi: 'Taux de coupure d’appels', moyen: '2', critique: '3', ecart: '30', unites: '% · % d’écart' },
  { kpi: 'Débit moyen (minimum)', moyen: '25', critique: '15', ecart: '20', unites: 'Mb/s · % d’écart' },
  { kpi: 'Latence', moyen: '60', critique: '100', ecart: '25', unites: 'ms · % d’écart' },
  { kpi: 'Disponibilité (minimum)', moyen: '99', critique: '98,5', ecart: '1', unites: '% · point' },
  { kpi: 'Trafic', moyen: null, critique: null, ecart: '50', unites: '% d’écart' },
]

export const regles = [
  { id: 'r1', cond: 'Taux de coupure > seuil et trafic élevé', cause: 'Saturation de la cellule', action: 'Prévoir une extension de capacité' },
  { id: 'r2', cond: 'Disponibilité < seuil critique', cause: 'Panne d’alimentation ou de transmission', action: 'Envoyer une équipe terrain sur le site' },
  { id: 'r3', cond: 'Débit en baisse de plus de 20 % vs historique', cause: 'Dégradation radio', action: 'Audit radio et vérification de l’antenne' },
  { id: 'r4', cond: 'Latence > seuil sur tout un site', cause: 'Congestion du lien de collecte', action: 'Augmenter la capacité du lien de collecte' },
]
