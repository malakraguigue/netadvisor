import { describe, expect, it } from 'vitest'
import { COLONNES_OFFICIELLES, TAILLE_MAX_OCTETS, normaliserNom, verifierFichier } from './fichierCsv'

const ENTETE = COLONNES_OFFICIELLES.join(';')
const LIGNE = '2026-11-01;CELL_001;Site_Tanger_01;Tanger;229;1.05;34.5;57;99.85'
const fichier = (contenu, nom = 'kpi.csv') => new File([contenu], nom, { type: 'text/csv' })

// Contrôles bloquants (ceux qui empêchent l'envoi), par leur texte
const bloquants = async (f) => (await verifierFichier(f)).filter((c) => c.bloquant).map((c) => c.texte)

describe('verifierFichier (US-07)', () => {
  it('accepte l’en-tête officiel du cahier des charges', async () => {
    const controles = await verifierFichier(fichier(`${ENTETE}\n${LIGNE}\n`))
    expect(controles.every((c) => !c.bloquant)).toBe(true)
    expect(controles.map((c) => c.texte)).toContain('9 colonnes attendues présentes')
  })

  it('tolère la casse, les accents et un autre ordre, et signale la colonne en trop', async () => {
    const entete = 'Cellule;DATE;Site;Région;Trafic;Taux coupure;Débit;Latence;Disponibilité;commentaire'
    const controles = await verifierFichier(fichier(`${entete}\n${LIGNE};ras\n`))
    expect(controles.filter((c) => c.bloquant)).toEqual([])
    expect(controles.map((c) => c.texte)).toContain('Colonnes ignorées par l’ETL : commentaire')
  })

  it('liste les colonnes manquantes avec leur nom dans le fichier', async () => {
    const entete = ENTETE.replace(';latence', '')
    expect(await bloquants(fichier(`${entete}\n${LIGNE}\n`))).toEqual(['Colonne manquante : latence'])
  })

  it('refuse le séparateur virgule en le nommant', async () => {
    expect(await bloquants(fichier(`${ENTETE.replaceAll(';', ',')}\n`))).toEqual([
      'Séparateur non reconnu : le fichier utilise la virgule (,), le séparateur attendu est le point-virgule (;)',
    ])
  })

  it('refuse un contenu JSON avec l’extension .csv', async () => {
    const [message] = await bloquants(fichier('{\n  "date": "2026-11-01"\n}\n'))
    expect(message).toMatch(/^Format non reconnu : le contenu ressemble à du JSON/)
  })

  it('refuse un fichier vide, ou qui ne contient que des espaces', async () => {
    expect(await bloquants(fichier(''))).toEqual(['Le fichier est vide'])
    expect(await bloquants(fichier(' \n\n'))).toEqual(['Le fichier est vide'])
  })

  it('refuse un en-tête sans aucune ligne de données', async () => {
    expect(await bloquants(fichier(`${ENTETE}\n\n`))).toEqual(['Aucune ligne de données (seulement l’en-tête)'])
  })

  it('refuse un fichier trop gros sans le lire', async () => {
    const gros = fichier('x')
    Object.defineProperty(gros, 'size', { value: TAILLE_MAX_OCTETS + 1 })
    expect(await bloquants(gros)).toEqual(['Taille 20,0 Mo, au-dessus de la limite de 20 Mo'])
  })

  it('refuse une autre extension que .csv', async () => {
    expect(await bloquants(fichier(`${ENTETE}\n${LIGNE}\n`, 'kpi.xlsx'))).toEqual(['Le fichier doit avoir l’extension .csv'])
  })
})

describe('normaliserNom', () => {
  it.each([
    ['Région', 'region'],
    ['  DISPONIBILITÉ ', 'disponibilite'],
    ['Taux coupure', 'taux_coupure'],
    ['taux-coupure', 'taux_coupure'],
    ['date_mesure', 'date_mesure'],
  ])('%s → %s', (nom, attendu) => {
    expect(normaliserNom(nom)).toBe(attendu)
  })
})
