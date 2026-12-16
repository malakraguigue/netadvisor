// Rôles de l'application (table ROLE)
export const ROLES = [
  { code: 'ANALYSTE', libelle: 'Analyste réseau' },
  { code: 'RESPONSABLE', libelle: 'Responsable technique' },
  { code: 'ADMIN', libelle: 'Administrateur' },
]

export const libelleRole = (code) => ROLES.find((role) => role.code === code)?.libelle ?? code
