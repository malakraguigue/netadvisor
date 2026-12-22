import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../api/anomalies.js'
import { ErreurApi } from '../api/client.js'
import AnomaliesPage from './AnomaliesPage.jsx'

const anomalie = (id, gravite, indicateur, valeur, operateur, reference, champs = {}) => ({
  id_anomalie: id,
  indicateur,
  type_detection: 'SEUIL',
  gravite,
  statut: 'ACTIVE',
  valeur_observee: valeur,
  valeur_reference: reference,
  operateur,
  date_detection: '2026-12-20T09:00:00',
  date_mesure: '2026-11-08T00:00:00',
  code_cellule: `CELL_00${id}`,
  code_site: 'Site_Tanger_01',
  region: 'Tanger',
  cause_probable: null,
  action_recommandee: null,
  ...champs,
})

// Réponse de l'API, déjà classée : critiques, moyennes, faibles (scénario 11)
const CRITIQUE = anomalie(3, 'CRITIQUE', 'TAUX_COUPURE', 8.2, '>', 5, {
  cause_probable: 'Problème de handover',
  action_recommandee: 'Vérifier le voisinage',
})
const MOYENNE = anomalie(5, 'MOYENNE', 'DEBIT', 6, '<', 10)
const FAIBLE = anomalie(1, 'FAIBLE', 'TAUX_COUPURE', 2.5, '>', 2)
const COMPTEURS = { CRITIQUE: 1, MOYENNE: 1, FAIBLE: 1, total: 3 }

const reponse = (anomalies, compteurs = COMPTEURS) => ({ compteurs, anomalies, limite: 500 })

const afficher = () =>
  render(
    <MemoryRouter>
      <AnomaliesPage />
    </MemoryRouter>,
  )

const lignes = async () => {
  const tableau = await screen.findByRole('table', { name: 'Anomalies classées par gravité' })
  return within(tableau).getAllByRole('row').slice(1)
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('Anomalies classées par gravité (US-25)', () => {
  it('affiche les anomalies dans l’ordre de l’API, la plus grave d’abord', async () => {
    vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([CRITIQUE, MOYENNE, FAIBLE]))
    afficher()
    const rangees = await lignes()
    expect(rangees.map((r) => within(r).getAllByRole('cell')[0].textContent)).toEqual(['Critique', 'Moyenne', 'Faible'])
    expect(rangees[0]).toHaveTextContent('CELL_003')
    expect(rangees[0]).toHaveTextContent('Taux de coupure')
    expect(rangees[0]).toHaveTextContent('8,2 %')
    expect(rangees[0]).toHaveTextContent('Seuil > 5 %')
    expect(rangees[1]).toHaveTextContent('6 Mbit/s')
    expect(rangees[1]).toHaveTextContent('Seuil < 10 Mbit/s')
    expect(api.listerAnomalies).toHaveBeenCalledWith('')
  })

  it('montre le nombre d’anomalies de chaque gravité', async () => {
    vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([CRITIQUE], { CRITIQUE: 2, MOYENNE: 3, FAIBLE: 1, total: 6 }))
    afficher()
    const groupe = screen.getByRole('group', { name: 'Filtrer par gravité' })
    expect(await within(groupe).findByRole('button', { name: 'Toutes · 6' })).toHaveAttribute('aria-pressed', 'true')
    expect(within(groupe).getByRole('button', { name: 'Critiques · 2' })).toBeInTheDocument()
    expect(within(groupe).getByRole('button', { name: 'Moyennes · 3' })).toBeInTheDocument()
    expect(within(groupe).getByRole('button', { name: 'Faibles · 1' })).toBeInTheDocument()
  })

  it('filtre par gravité en interrogeant l’API', async () => {
    const lister = vi
      .spyOn(api, 'listerAnomalies')
      .mockResolvedValueOnce(reponse([CRITIQUE, MOYENNE, FAIBLE]))
      .mockResolvedValueOnce(reponse([MOYENNE]))
    afficher()
    await lignes()
    await userEvent.click(screen.getByRole('button', { name: 'Moyennes · 1' }))
    expect(lister).toHaveBeenLastCalledWith('MOYENNE')
    expect(await screen.findByRole('button', { name: 'Moyennes · 1' })).toHaveAttribute('aria-pressed', 'true')
    expect(await lignes()).toHaveLength(1)
  })

  it('affiche le détail de la plus grave, puis celui choisi', async () => {
    vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([CRITIQUE, MOYENNE, FAIBLE]))
    afficher()
    await lignes()
    const detail = screen.getByRole('complementary', { name: 'Détail de l’anomalie' })
    expect(detail).toHaveTextContent('A-3')
    expect(detail).toHaveTextContent('Problème de handover')
    expect(within(detail).getByRole('link', { name: 'Suivre la recommandation' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Voir le détail de A-5' }))
    expect(detail).toHaveTextContent('Débit moyen')
    expect(detail).toHaveTextContent('Aucune recommandation générée')
  })

  it('indique quand il n’y a aucune anomalie', async () => {
    vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([], { CRITIQUE: 0, MOYENNE: 0, FAIBLE: 0, total: 0 }))
    afficher()
    expect(await screen.findByText('Aucune anomalie active.')).toBeInTheDocument()
  })

  it('signale que la liste est limitée aux plus graves', async () => {
    vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([CRITIQUE], { CRITIQUE: 700, MOYENNE: 0, FAIBLE: 0, total: 700 }))
    afficher()
    expect(await screen.findByText('Les 1 anomalies les plus graves sont affichées sur 700.')).toBeInTheDocument()
  })

  it('affiche l’erreur de l’API', async () => {
    vi.spyOn(api, 'listerAnomalies').mockRejectedValue(new ErreurApi(503, 'Base de données injoignable.'))
    afficher()
    expect(await screen.findByRole('alert')).toHaveTextContent('Base de données injoignable.')
  })
})
