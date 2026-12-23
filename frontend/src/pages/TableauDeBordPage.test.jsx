import { configure, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import * as apiAnomalies from '../api/anomalies.js'
import { ErreurApi } from '../api/client.js'
import * as apiKpi from '../api/kpi.js'
import * as session from '../session.js'
import TableauDeBordPage from './TableauDeBordPage.jsx'

const UNITES = {
  trafic_total: 'Go',
  taux_coupure_moyen: '%',
  debit_moyen: 'Mbit/s',
  latence_moyenne: 'ms',
  disponibilite_moyenne: '%',
  score_qos_moyen: '/100',
}

const resume = (champs = {}) => ({
  nb_mesures: 70,
  trafic_total: 1234.5,
  taux_coupure_moyen: 2.35,
  debit_moyen: 18.2,
  latence_moyenne: 45,
  disponibilite_moyenne: 99.12,
  score_qos_moyen: 81.4,
  premiere_mesure: '2026-11-01T00:00:00',
  derniere_mesure: '2026-11-30T00:00:00',
  base_vide: false,
  unites: UNITES,
  ...champs,
})

const point = (instant, trafic) => ({
  instant,
  nb_mesures: 10,
  trafic_total: trafic,
  taux_coupure_moyen: 2.1,
  debit_moyen: 18,
  latence_moyenne: 44,
  disponibilite_moyenne: 99.2,
  score_qos_moyen: 80,
})

const EVOLUTION = {
  granularite: 'jour',
  unites: UNITES,
  points: [point('2026-11-29T00:00:00', 170), point('2026-11-30T00:00:00', 180.5)],
}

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

// RG-DSH-01 : la semaine qui se termine à la dernière mesure (30/11), pas à la date du jour
const SEMAINE = { debut: '2026-11-24', fin: '2026-11-30', region: '', site: '', cellule: '' }

const connecte = (role) => vi.spyOn(session, 'lireSession').mockReturnValue({ utilisateur: { role } })

const afficher = () =>
  render(
    <MemoryRouter>
      <TableauDeBordPage />
    </MemoryRouter>,
  )

const carte = (libelle) => screen.getByRole('group', { name: libelle })

beforeAll(() => {
  // La première page chargée importe recharts : 1 s ne suffit pas quand toute la suite tourne
  configure({ asyncUtilTimeout: 10000 })
  // recharts mesure son conteneur avec ResizeObserver, absent de jsdom
  globalThis.ResizeObserver ??= class {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
})

beforeEach(() => {
  vi.restoreAllMocks()
  // jsdom ne mesure pas les éléments : recharts prévient que le graphique fait 0 px de large
  const avertir = console.warn
  vi.spyOn(console, 'warn').mockImplementation((...messages) => {
    if (!String(messages[0]).includes('of chart should be greater than 0')) avertir(...messages)
  })
  connecte('ANALYSTE')
  vi.spyOn(apiAnomalies, 'lireLieux').mockResolvedValue(LIEUX)
})

describe('KPI principaux (US-17)', () => {
  it('affiche les 5 KPI avec leur unité, sur la semaine de la dernière mesure', async () => {
    const lire = vi.spyOn(apiKpi, 'lireResume').mockResolvedValue(resume())
    vi.spyOn(apiKpi, 'lireEvolution').mockResolvedValue(EVOLUTION)
    afficher()

    expect(await screen.findByRole('group', { name: 'Trafic' })).toHaveTextContent('1 234,5 Go')
    expect(carte('Taux de coupure d’appels')).toHaveTextContent('2,35 %')
    expect(carte('Débit moyen')).toHaveTextContent('18,2 Mbit/s')
    expect(carte('Latence moyenne')).toHaveTextContent('45 ms')
    expect(carte('Disponibilité')).toHaveTextContent('99,12 %')
    expect(carte('Trafic')).toHaveTextContent('Total sur la période')

    expect(lire).toHaveBeenNthCalledWith(1, {})
    expect(lire).toHaveBeenLastCalledWith(SEMAINE)
    expect(apiKpi.lireEvolution).toHaveBeenLastCalledWith(SEMAINE)
    expect(screen.getByText('Du 24/11/2026 au 30/11/2026 · 70 mesures')).toBeInTheDocument()
    expect(screen.getByLabelText('Du')).toHaveValue('2026-11-24')
    expect(screen.getByLabelText('Au')).toHaveValue('2026-11-30')
  })

  it('affiche un tiret pour un KPI sans valeur et un message sans mesure', async () => {
    vi.spyOn(apiKpi, 'lireResume')
      .mockResolvedValueOnce(resume())
      .mockResolvedValue(resume({ nb_mesures: 0, trafic_total: null, taux_coupure_moyen: null }))
    vi.spyOn(apiKpi, 'lireEvolution').mockResolvedValue({ ...EVOLUTION, points: [] })
    afficher()

    expect(await screen.findByRole('group', { name: 'Trafic' })).toHaveTextContent('—')
    expect(screen.getByText('Aucune mesure pour ces filtres.')).toBeInTheDocument()
  })

  it('invite l’analyste à importer un premier fichier quand la base est vide', async () => {
    vi.spyOn(apiKpi, 'lireResume').mockResolvedValue(resume({ nb_mesures: 0, base_vide: true, derniere_mesure: null }))
    const evolution = vi.spyOn(apiKpi, 'lireEvolution')
    afficher()

    expect(await screen.findByText('Aucune donnée chargée')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Importer un fichier' })).toHaveAttribute('href', '/import')
    expect(screen.queryByRole('form', { name: 'Filtres du tableau de bord' })).not.toBeInTheDocument()
    expect(evolution).not.toHaveBeenCalled()
  })

  it('ne propose pas l’import au responsable technique (lecture seule)', async () => {
    connecte('RESPONSABLE')
    vi.spyOn(apiKpi, 'lireResume').mockResolvedValue(resume({ nb_mesures: 0, base_vide: true, derniere_mesure: null }))
    afficher()

    expect(await screen.findByText(/dès qu’un analyste ou l’administrateur aura importé/)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Importer/ })).not.toBeInTheDocument()
  })

  it('affiche le message de l’API en cas d’erreur', async () => {
    vi.spyOn(apiKpi, 'lireResume').mockRejectedValue(new ErreurApi(0, "Le serveur ne répond pas. Vérifiez que l'API est lancée."))
    afficher()

    expect(await screen.findByRole('alert')).toHaveTextContent('Le serveur ne répond pas.')
  })
})

describe('Filtres (US-18)', () => {
  beforeEach(() => {
    vi.spyOn(apiKpi, 'lireResume').mockResolvedValue(resume())
    vi.spyOn(apiKpi, 'lireEvolution').mockResolvedValue(EVOLUTION)
  })

  const options = (libelle) => within(screen.getByLabelText(libelle)).getAllByRole('option').map((o) => o.textContent)

  it('restreint les sites à la région choisie, puis les cellules au site choisi', async () => {
    const utilisateur = userEvent.setup()
    afficher()
    await screen.findByRole('option', { name: 'Tétouan' })

    expect(options('Site')).toEqual(['Tous les sites', 'Site_Tanger_01', 'Site_Tanger_02', 'Site_Tetouan_01'])
    await utilisateur.selectOptions(screen.getByLabelText('Région'), 'Tanger')
    expect(options('Site')).toEqual(['Tous les sites', 'Site_Tanger_01', 'Site_Tanger_02'])
    expect(options('Cellule')).toEqual(['Toutes les cellules', 'CELL_001', 'CELL_002', 'CELL_003'])
    await utilisateur.selectOptions(screen.getByLabelText('Site'), 'Site_Tanger_02')
    expect(options('Cellule')).toEqual(['Toutes les cellules', 'CELL_003'])
  })

  it('met à jour les KPI et les graphiques avec les filtres cumulés', async () => {
    const utilisateur = userEvent.setup()
    afficher()
    await screen.findByRole('option', { name: 'Tétouan' })

    await utilisateur.selectOptions(screen.getByLabelText('Région'), 'Tanger')
    await utilisateur.selectOptions(screen.getByLabelText('Site'), 'Site_Tanger_01')
    await utilisateur.selectOptions(screen.getByLabelText('Cellule'), 'CELL_002')
    await utilisateur.click(screen.getByRole('button', { name: 'Appliquer les filtres' }))

    const attendus = { ...SEMAINE, region: 'Tanger', site: 'Site_Tanger_01', cellule: 'CELL_002' }
    await waitFor(() => expect(apiKpi.lireResume).toHaveBeenLastCalledWith(attendus))
    expect(apiKpi.lireEvolution).toHaveBeenLastCalledWith(attendus)
  })

  it('réinitialise tous les filtres à la période par défaut', async () => {
    const utilisateur = userEvent.setup()
    afficher()
    await screen.findByRole('option', { name: 'Tétouan' })

    await utilisateur.selectOptions(screen.getByLabelText('Région'), 'Tétouan')
    await utilisateur.click(screen.getByRole('button', { name: 'Appliquer les filtres' }))
    await waitFor(() => expect(apiKpi.lireResume).toHaveBeenLastCalledWith({ ...SEMAINE, region: 'Tétouan' }))

    await utilisateur.click(screen.getByRole('button', { name: 'Réinitialiser' }))
    await waitFor(() => expect(apiKpi.lireResume).toHaveBeenLastCalledWith(SEMAINE))
    expect(screen.getByLabelText('Région')).toHaveValue('')
  })

  it('refuse une période dont la fin précède le début', async () => {
    const utilisateur = userEvent.setup()
    afficher()
    await screen.findByRole('group', { name: 'Trafic' })
    const appels = apiKpi.lireResume.mock.calls.length

    await utilisateur.clear(screen.getByLabelText('Au'))
    await utilisateur.type(screen.getByLabelText('Au'), '2026-11-20')

    expect(screen.getByRole('alert')).toHaveTextContent('la date de fin doit être égale ou postérieure à la date de début')
    expect(screen.getByRole('button', { name: 'Appliquer les filtres' })).toBeDisabled()
    expect(apiKpi.lireResume).toHaveBeenCalledTimes(appels)
  })
})

describe('Évolution des KPI (US-19)', () => {
  it('affiche un graphique par KPI avec son unité et la granularité', async () => {
    vi.spyOn(apiKpi, 'lireResume').mockResolvedValue(resume())
    vi.spyOn(apiKpi, 'lireEvolution').mockResolvedValue(EVOLUTION)
    afficher()

    const section = await screen.findByRole('region', { name: 'Évolution des KPI' })
    const titres = within(section)
      .getAllByRole('heading', { level: 3 })
      .map((h) => h.textContent)
    expect(titres).toEqual([
      'Trafic (Go)',
      'Taux de coupure d’appels (%)',
      'Débit moyen (Mbit/s)',
      'Latence moyenne (ms)',
      'Disponibilité (%)',
    ])
    expect(within(section).getByText('Un point par jour')).toBeInTheDocument()
    expect(within(section).getByRole('img', { name: 'Trafic en Go, 2 points' })).toBeInTheDocument()
  })

  it('indique la granularité horaire choisie par l’API pour une période courte', async () => {
    vi.spyOn(apiKpi, 'lireResume').mockResolvedValue(resume())
    vi.spyOn(apiKpi, 'lireEvolution').mockResolvedValue({
      ...EVOLUTION,
      granularite: 'heure',
      points: [point('2026-11-30T08:00:00', 10), point('2026-11-30T09:00:00', 12)],
    })
    afficher()

    expect(await screen.findByText('Un point par heure')).toBeInTheDocument()
  })
})
