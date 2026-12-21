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

const reponse = (anomalies, compteurs = COMPTEURS, pages = {}) => ({
  compteurs,
  anomalies,
  total: compteurs.total,
  page: 1,
  taille: 50,
  nb_pages: 1,
  ...pages,
})

const LIEUX = [
  {
    region: 'Tanger',
    sites: [
      { code_site: 'Site_Tanger_01', nom: null, cellules: ['CELL_001', 'CELL_002'] },
      { code_site: 'Site_Tanger_02', nom: null, cellules: ['CELL_003'] },
    ],
  },
  { region: 'Tétouan', sites: [{ code_site: 'Site_Tetouan_01', nom: null, cellules: ['CELL_005'] }] },
]

const SANS_FILTRE = { debut: '', fin: '', region: '', site: '', cellule: '', indicateur: '', type_detection: '' }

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
  vi.spyOn(api, 'lireLieux').mockResolvedValue(LIEUX)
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
    expect(api.listerAnomalies).toHaveBeenCalledWith({ ...SANS_FILTRE, gravite: '', page: 1 })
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
    expect(lister).toHaveBeenLastCalledWith({ ...SANS_FILTRE, gravite: 'MOYENNE', page: 1 })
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

  it('affiche l’erreur de l’API', async () => {
    vi.spyOn(api, 'listerAnomalies').mockRejectedValue(new ErreurApi(503, 'Base de données injoignable.'))
    afficher()
    expect(await screen.findByRole('alert')).toHaveTextContent('Base de données injoignable.')
  })
})

describe('Liste des anomalies actives : filtres et pages (US-26)', () => {
  it('applique les filtres de lieu, d’indicateur, de type et de période', async () => {
    const lister = vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([CRITIQUE, MOYENNE, FAIBLE]))
    afficher()
    await lignes()
    const formulaire = screen.getByRole('form', { name: 'Filtres des anomalies' })
    await userEvent.selectOptions(within(formulaire).getByLabelText('Région'), 'Tanger')
    // listes en cascade : seulement les sites et cellules de Tanger
    expect(within(formulaire).getByLabelText('Site')).not.toHaveTextContent('Site_Tetouan_01')
    await userEvent.selectOptions(within(formulaire).getByLabelText('Site'), 'Site_Tanger_01')
    expect(within(formulaire).getByLabelText('Cellule')).not.toHaveTextContent('CELL_003')
    await userEvent.selectOptions(within(formulaire).getByLabelText('Cellule'), 'CELL_002')
    await userEvent.selectOptions(within(formulaire).getByLabelText('Indicateur'), 'TAUX_COUPURE')
    await userEvent.selectOptions(within(formulaire).getByLabelText('Type de détection'), 'SEUIL')
    await userEvent.type(within(formulaire).getByLabelText('Mesures du'), '2026-11-01')
    await userEvent.type(within(formulaire).getByLabelText('Au'), '2026-11-30')
    expect(lister).toHaveBeenCalledTimes(1) // rien n'est envoyé avant « Filtrer »
    await userEvent.click(within(formulaire).getByRole('button', { name: 'Filtrer' }))
    expect(lister).toHaveBeenLastCalledWith({
      debut: '2026-11-01',
      fin: '2026-11-30',
      region: 'Tanger',
      site: 'Site_Tanger_01',
      cellule: 'CELL_002',
      indicateur: 'TAUX_COUPURE',
      type_detection: 'SEUIL',
      gravite: '',
      page: 1,
    })

    await userEvent.click(within(formulaire).getByRole('button', { name: 'Réinitialiser' }))
    expect(lister).toHaveBeenLastCalledWith({ ...SANS_FILTRE, gravite: '', page: 1 })
    expect(within(formulaire).getByLabelText('Région')).toHaveValue('')
  })

  it('refuse une période inversée', async () => {
    const lister = vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([CRITIQUE]))
    afficher()
    await lignes()
    const formulaire = screen.getByRole('form', { name: 'Filtres des anomalies' })
    await userEvent.type(within(formulaire).getByLabelText('Mesures du'), '2026-11-30')
    await userEvent.type(within(formulaire).getByLabelText('Au'), '2026-11-01')
    expect(within(formulaire).getByRole('alert')).toHaveTextContent('antérieure ou égale')
    expect(within(formulaire).getByRole('button', { name: 'Filtrer' })).toBeDisabled()
    expect(lister).toHaveBeenCalledTimes(1)
  })

  it('indique quand aucune anomalie ne correspond aux filtres', async () => {
    const vide = { CRITIQUE: 0, MOYENNE: 0, FAIBLE: 0, total: 0 }
    vi.spyOn(api, 'listerAnomalies').mockResolvedValueOnce(reponse([CRITIQUE])).mockResolvedValueOnce(reponse([], vide))
    afficher()
    await lignes()
    const formulaire = screen.getByRole('form', { name: 'Filtres des anomalies' })
    await userEvent.selectOptions(within(formulaire).getByLabelText('Région'), 'Tétouan')
    await userEvent.click(within(formulaire).getByRole('button', { name: 'Filtrer' }))
    expect(await screen.findByText('Aucune anomalie active pour ces filtres.')).toBeInTheDocument()
  })

  it('passe d’une page à l’autre en gardant les filtres', async () => {
    const lister = vi
      .spyOn(api, 'listerAnomalies')
      .mockResolvedValueOnce(reponse([CRITIQUE, MOYENNE], COMPTEURS, { total: 120, nb_pages: 3 }))
      .mockResolvedValueOnce(reponse([FAIBLE], COMPTEURS, { total: 120, page: 2, nb_pages: 3 }))
    afficher()
    await lignes()
    const pages = screen.getByRole('navigation', { name: 'Pages des anomalies' })
    expect(pages).toHaveTextContent('Page 1 sur 3 · 120 anomalies')
    expect(within(pages).getByRole('button', { name: 'Précédente' })).toBeDisabled()
    await userEvent.click(within(pages).getByRole('button', { name: 'Suivante' }))
    expect(lister).toHaveBeenLastCalledWith({ ...SANS_FILTRE, gravite: '', page: 2 })
    expect(await screen.findByRole('navigation', { name: 'Pages des anomalies' })).toHaveTextContent('Page 2 sur 3')
    expect(await lignes()).toHaveLength(1)
  })

  it('n’affiche pas de pagination quand tout tient sur une page', async () => {
    vi.spyOn(api, 'listerAnomalies').mockResolvedValue(reponse([CRITIQUE]))
    afficher()
    await lignes()
    expect(screen.queryByRole('navigation', { name: 'Pages des anomalies' })).not.toBeInTheDocument()
  })
})
