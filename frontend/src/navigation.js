import {
  IconeAdministration,
  IconeAnomalies,
  IconeImport,
  IconeRecommandations,
  IconeTableauDeBord,
} from './components/icons'

// Entrées du menu, dans l'ordre du prototype.
// « aussi » : autres pages qui allument la même entrée du menu.
// « droit » : fonction de la matrice (src/droits.js) ; l'entrée est cachée aux rôles sans accès (US-02).
// « cacheSi » : entrée cachée aux rôles qui ont ce droit (ils y accèdent déjà par une autre entrée).
// « badgeAnomalies » : affiche le nombre d'anomalies actives, lu dans l'API (US-26).
export const entreesMenu = [
  { chemin: '/tableau-de-bord', libelle: 'Tableau de bord', Icone: IconeTableauDeBord, droit: 'tableau_de_bord' },
  { chemin: '/import', libelle: 'Import et export', Icone: IconeImport, aussi: ['/imports'], droit: 'imports' },
  // Le responsable consulte l'historique sans pouvoir importer : entrée à part pour lui
  { chemin: '/imports', libelle: 'Historique des imports', Icone: IconeImport, droit: 'historique_imports', cacheSi: 'imports' },
  { chemin: '/anomalies', libelle: 'Anomalies', Icone: IconeAnomalies, badgeAnomalies: true, droit: 'anomalies' },
  { chemin: '/recommandations', libelle: 'Recommandations', Icone: IconeRecommandations, droit: 'recommandations' },
  { chemin: '/administration', libelle: 'Administration', Icone: IconeAdministration, aussi: ['/utilisateurs'], droit: 'administration' },
]

// Rôles : page d'arrivée après la connexion et couleurs de l'avatar dans le menu.
// Les clés correspondent aux codes de la table ROLE (ANALYSTE, RESPONSABLE, ADMIN).
export const roles = {
  ANALYSTE: {
    accueil: '/tableau-de-bord',
    nom: 'Analyste réseau',
    fond: '#8B6A9F',
    texte: '#FFFFFF',
  },
  RESPONSABLE: {
    accueil: '/recommandations',
    nom: 'Responsable technique',
    fond: '#C4898E',
    texte: '#14213D',
  },
  ADMIN: {
    accueil: '/administration',
    nom: 'Administrateur',
    fond: '#3C7DC4',
    texte: '#FFFFFF',
  },
}

// Page d'arrivée du rôle (tableau de bord si le rôle est inconnu)
export const accueilDuRole = (code) => (roles[code] ?? roles.ANALYSTE).accueil

// Initiales affichées dans l'avatar : « Dounia Khayar » → « DK »
export const initiales = (nomComplet = '') =>
  nomComplet
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((mot) => mot[0].toUpperCase())
    .join('') || '?'
