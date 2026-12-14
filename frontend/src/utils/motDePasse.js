// Même règle que le back (backend/app/securite/mots_de_passe.py). Le back revérifie toujours.
export function reglesMotDePasse(motDePasse) {
  return [
    { libelle: 'Au moins 8 caractères', ok: motDePasse.length >= 8 },
    { libelle: 'Une majuscule', ok: /[A-Z]/.test(motDePasse) },
    { libelle: 'Une minuscule', ok: /[a-z]/.test(motDePasse) },
    { libelle: 'Un chiffre', ok: /\d/.test(motDePasse) },
  ]
}

export const motDePasseValide = (motDePasse) =>
  reglesMotDePasse(motDePasse).every((regle) => regle.ok) && new TextEncoder().encode(motDePasse).length <= 72
