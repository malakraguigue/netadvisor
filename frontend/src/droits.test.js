import { describe, expect, it } from 'vitest'
import { fonctionDeLaPage, peut, peutOuvrir } from './droits'

describe('Matrice des droits (US-02)', () => {
  it('respecte les critères du ticket', () => {
    expect(peut('ANALYSTE', 'administration')).toBe(false)
    expect(peut('RESPONSABLE', 'imports')).toBe(false)
    expect(peut('RESPONSABLE', 'historique_imports')).toBe(true) // en lecture
    expect(peut('RESPONSABLE', 'administration')).toBe(false)
    expect(peut('ADMIN', 'administration')).toBe(true)
  })

  it('associe chaque page à sa fonction', () => {
    expect(fonctionDeLaPage('/imports/12/rapport')).toBe('historique_imports')
    expect(fonctionDeLaPage('/import')).toBe('imports')
    expect(fonctionDeLaPage('/utilisateurs')).toBe('administration')
    expect(fonctionDeLaPage('/importation')).toBe(null)
  })

  it('refuse un rôle inconnu', () => {
    expect(peutOuvrir('INVITE', '/tableau-de-bord')).toBe(false)
  })
})
