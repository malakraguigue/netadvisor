import {
  IconeAdministration,
  IconeAnomalies,
  IconeImport,
  IconeRecommandations,
  IconeTableauDeBord,
} from './components/icons'

export const CLE_ROLE = 'netadvisor_role'

// Entrées du menu, dans l'ordre du prototype.
// « aussi » : autres pages qui allument la même entrée du menu.
// Le filtrage selon le rôle sera ajouté par US-02.
export const entreesMenu = [
  { chemin: '/tableau-de-bord', libelle: 'Tableau de bord', Icone: IconeTableauDeBord },
  { chemin: '/import', libelle: 'Import et export', Icone: IconeImport, aussi: ['/imports'] },
  { chemin: '/anomalies', libelle: 'Anomalies', Icone: IconeAnomalies, badge: 22 },
  { chemin: '/recommandations', libelle: 'Recommandations', Icone: IconeRecommandations },
  { chemin: '/administration', libelle: 'Administration', Icone: IconeAdministration, aussi: ['/utilisateurs'] },
]

// Rôles : libellé du bouton, page d'arrivée et profil affiché dans le menu
export const roles = {
  analyste: {
    bouton: 'Analyste',
    accueil: '/tableau-de-bord',
    destination: 'le tableau de bord',
    nom: 'Analyste réseau',
    initiales: 'AR',
    fond: '#8B6A9F',
    texte: '#FFFFFF',
  },
  responsable: {
    bouton: 'Responsable',
    accueil: '/recommandations',
    destination: 'le suivi des recommandations',
    nom: 'Responsable technique',
    initiales: 'RT',
    fond: '#C4898E',
    texte: '#14213D',
  },
  admin: {
    bouton: 'Admin',
    accueil: '/administration',
    destination: 'l’administration',
    nom: 'Administrateur',
    initiales: 'AD',
    fond: '#3C7DC4',
    texte: '#FFFFFF',
  },
}

export const accueilParRole = Object.fromEntries(Object.entries(roles).map(([k, r]) => [k, r.accueil]))
