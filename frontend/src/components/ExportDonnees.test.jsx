import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import ExportDonnees from './ExportDonnees'
import * as api from '../api/exports.js'
import { ErreurApi } from '../api/client.js'

const VALEURS = {
  regions: ['Rabat', 'Tanger'],
  sites: [
    { code: 'Site_Rabat_01', region: 'Rabat' },
    { code: 'Site_Tanger_01', region: 'Tanger' },
    { code: 'Site_Tanger_02', region: 'Tanger' },
  ],
  cellules: [
    { code: 'CELL_R1', site: 'Site_Rabat_01' },
    { code: 'CELL_T1', site: 'Site_Tanger_01' },
    { code: 'CELL_T2', site: 'Site_Tanger_02' },
  ],
}

const options = (libelle) =>
  within(screen.getByLabelText(libelle))
    .getAllByRole('option')
    .map((o) => o.textContent)
const choisir = (libelle, valeur) => fireEvent.change(screen.getByLabelText(libelle), { target: { value: valeur } })

beforeEach(() => {
  vi.restoreAllMocks()
  vi.spyOn(api, 'lireValeursDesFiltres').mockResolvedValue(VALEURS)
})

describe('Export des données traitées (US-09)', () => {
  it('propose des sites et des cellules limités à la région puis au site choisis', async () => {
    render(<ExportDonnees />)
    expect(await screen.findByRole('option', { name: 'Tanger' })).toBeInTheDocument()
    expect(options('Cellule')).toHaveLength(4)

    choisir('Région', 'Tanger')
    expect(options('Site')).toEqual(['Tous les sites', 'Site_Tanger_01', 'Site_Tanger_02'])
    expect(options('Cellule')).toEqual(['Toutes les cellules', 'CELL_T1', 'CELL_T2'])

    choisir('Site', 'Site_Tanger_02')
    expect(options('Cellule')).toEqual(['Toutes les cellules', 'CELL_T2'])

    // Changer de région vide le site choisi
    choisir('Région', 'Rabat')
    expect(screen.getByLabelText('Site')).toHaveValue('')
  })

  it('exporte avec les filtres choisis', async () => {
    const exporter = vi.spyOn(api, 'exporterDonnees').mockResolvedValue(undefined)
    render(<ExportDonnees />)
    await screen.findByRole('option', { name: 'Tanger' })
    fireEvent.change(screen.getByLabelText('Du'), { target: { value: '2026-11-01' } })
    fireEvent.change(screen.getByLabelText('Au'), { target: { value: '2026-11-07' } })
    choisir('Région', 'Tanger')
    fireEvent.click(screen.getByRole('button', { name: /Exporter en CSV/ }))

    expect(await screen.findByRole('status')).toHaveTextContent('Le fichier CSV a été téléchargé.')
    expect(exporter).toHaveBeenCalledWith({
      date_debut: '2026-11-01',
      date_fin: '2026-11-07',
      region: 'Tanger',
      site: '',
      cellule: '',
    })
  })

  it('affiche le message de l’API quand il n’y a rien à exporter', async () => {
    vi.spyOn(api, 'exporterDonnees').mockRejectedValue(
      new ErreurApi(404, "Aucune donnée ne correspond aux filtres : il n'y a rien à exporter."),
    )
    render(<ExportDonnees />)
    fireEvent.click(screen.getByRole('button', { name: /Exporter en CSV/ }))
    expect(await screen.findByRole('alert')).toHaveTextContent("Aucune donnée ne correspond aux filtres : il n'y a rien à exporter.")
  })

  it('bloque une période dont le début est après la fin', async () => {
    const exporter = vi.spyOn(api, 'exporterDonnees')
    render(<ExportDonnees />)
    fireEvent.change(screen.getByLabelText('Du'), { target: { value: '2026-11-07' } })
    fireEvent.change(screen.getByLabelText('Au'), { target: { value: '2026-11-01' } })
    expect(screen.getByRole('alert')).toHaveTextContent('La date de début doit être antérieure ou égale à la date de fin.')
    expect(screen.getByRole('button', { name: /Exporter en CSV/ })).toBeDisabled()
    expect(exporter).not.toHaveBeenCalled()
  })
})
