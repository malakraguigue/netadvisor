// Matrice des droits par rôle (US-02), la même que backend/app/securite/matrice.py.
// Conforme à la matrice des droits des règles de gestion.
// Le front cache ce qui n'est pas autorisé ; c'est l'API qui interdit vraiment (403).

const TOUS = ['ANALYSTE', 'RESPONSABLE', 'ADMIN']

export const DROITS = {
  tableau_de_bord: TOUS,
  imports: ['ANALYSTE', 'ADMIN'], // import d'un fichier et export des données
  historique_imports: TOUS, // historique des imports et rapports de qualité, en lecture
  anomalies: TOUS,
  recommandations: TOUS,
  administration: ['ADMIN'], // comptes, seuils, règles
}

// Page → fonction de la matrice (le premier préfixe qui correspond)
const PAGES = [
  ['/tableau-de-bord', 'tableau_de_bord'],
  ['/imports', 'historique_imports'],
  ['/import', 'imports'],
  ['/anomalies', 'anomalies'],
  ['/recommandations', 'recommandations'],
  ['/administration', 'administration'],
  ['/utilisateurs', 'administration'],
]

export const peut = (role, fonction) => (DROITS[fonction] ?? []).includes(role)

export function fonctionDeLaPage(chemin) {
  const page = PAGES.find(([prefixe]) => chemin === prefixe || chemin.startsWith(`${prefixe}/`))
  return page?.[1] ?? null
}

// Une page inconnue de la matrice reste accessible à toute personne connectée
export function peutOuvrir(role, chemin) {
  const fonction = fonctionDeLaPage(chemin)
  return fonction === null || peut(role, fonction)
}
