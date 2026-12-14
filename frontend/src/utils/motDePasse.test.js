import { describe, expect, it } from 'vitest'
import { motDePasseValide, reglesMotDePasse } from './motDePasse.js'

describe('règles du mot de passe (identiques au back)', () => {
  it('accepte un mot de passe conforme', () => {
    expect(motDePasseValide('Reseau2026')).toBe(true)
  })

  it.each(['Ab1', 'reseau2026', 'RESEAU2026', 'ReseauTelecom', 'Aa1' + 'x'.repeat(70)])('refuse %s', (mdp) => {
    expect(motDePasseValide(mdp)).toBe(false)
  })

  it('indique les règles non respectées', () => {
    const manquantes = reglesMotDePasse('abc').filter((r) => !r.ok).map((r) => r.libelle)
    expect(manquantes).toEqual(['Au moins 8 caractères', 'Une majuscule', 'Un chiffre'])
  })
})
