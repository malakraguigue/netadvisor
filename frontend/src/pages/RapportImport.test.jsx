import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import HistoriqueImports from './HistoriqueImports.jsx'
import RapportImport from './RapportImport.jsx'
import * as api from '../api/imports.js'

const RAPPORT = {
  id_import: 7, nom_fichier: 'kpi_decembre.csv', date_import: '2026-12-14T09:30:00', statut: 'PARTIEL',
  libelle_statut: 'Partiel (lignes rejetées)', importe_par: 'Dounia Khayar', nb_lignes_lues: 100,
  nb_lignes_chargees: 90, nb_lignes_rejetees: 6, nb_lignes_corrigees: 0, nb_doublons: 4,
  nb_valeurs_manquantes: 12, colonnes_ignorees: 'commentaire', message_erreur: null,
  controle: { applicable: true, lignes_lues: 100, chargees_rejetees_doublons: 100, coherent: true, nb_lignes_non_chargees: 0 },
}

function afficher(chemin) {
  render(
    <MemoryRouter initialEntries={[chemin]}>
      <Routes>
        <Route path="/imports" element={<HistoriqueImports />} />
        <Route path="/imports/:idImport/rapport" element={<RapportImport />} />
      </Routes>
    </MemoryRouter>,
  )
  return userEvent.setup()
}

const compteur = (libelle) => screen.getByRole('rowheader', { name: libelle }).nextSibling.textContent

describe('rapport de qualité', () => {
  beforeEach(() => {
    vi.spyOn(api, 'listerRejets').mockResolvedValue([])
  })

  it('affiche les lignes rejetées avec leur motif', async () => {
    vi.spyOn(api, 'lireRapport').mockResolvedValue({ ...RAPPORT, nb_lignes_rejetees: 30 })
    const lister = vi.spyOn(api, 'listerRejets').mockResolvedValue([
      { numero_ligne: 17, motif: 'VALEUR_INVALIDE : disponibilite = 150', contenu_brut: '2026-11-04;CELL_001' },
    ])
    const user = afficher('/imports/7/rapport')
    expect(await screen.findByText(/VALEUR_INVALIDE/)).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '17' })).toBeInTheDocument()
    expect(lister).toHaveBeenCalledWith('7', 0, 25)

    await user.click(screen.getByRole('button', { name: 'Page suivante' }))
    expect(lister).toHaveBeenCalledWith('7', 25, 25)
  })

  it("n'affiche pas le tableau des rejets si aucune ligne n'est rejetée", async () => {
    vi.spyOn(api, 'lireRapport').mockResolvedValue({ ...RAPPORT, nb_lignes_rejetees: 0 })
    afficher('/imports/7/rapport')
    expect(await screen.findByText('Lignes lues')).toBeInTheDocument()
    expect(screen.queryByRole('table', { name: 'Lignes rejetées' })).not.toBeInTheDocument()
  })

  it("s'ouvre depuis l'historique et affiche tous les compteurs", async () => {
    vi.spyOn(api, 'listerImports').mockResolvedValue([RAPPORT])
    const lire = vi.spyOn(api, 'lireRapport').mockResolvedValue(RAPPORT)
    const user = afficher('/imports')

    await user.click(await screen.findByRole('link', { name: 'Rapport de kpi_decembre.csv' }))

    expect(await screen.findByRole('heading', { name: 'Rapport de qualité' })).toBeInTheDocument()
    expect(lire).toHaveBeenCalledWith('7')
    expect(compteur('Lignes lues')).toBe('100')
    expect(compteur('Lignes chargées')).toBe('90')
    expect(compteur('Lignes rejetées')).toBe('6')
    expect(compteur('Lignes corrigées')).toBe('0')
    expect(compteur('Doublons supprimés')).toBe('4')
    expect(compteur('Valeurs manquantes traitées')).toBe('12')
    expect(screen.getByText(/Contrôle OK : 100 lues = 90 chargées \+ 6 rejetées \+ 4 doublons/)).toBeInTheDocument()
  })

  it('exporte le rapport en CSV', async () => {
    vi.spyOn(api, 'lireRapport').mockResolvedValue(RAPPORT)
    const exporter = vi.spyOn(api, 'exporterRapportCsv').mockResolvedValue()
    const user = afficher('/imports/7/rapport')
    await user.click(await screen.findByRole('button', { name: 'Exporter en CSV' }))
    expect(exporter).toHaveBeenCalledWith('7')
  })

  it('signale un contrôle incohérent', async () => {
    vi.spyOn(api, 'lireRapport').mockResolvedValue({
      ...RAPPORT, nb_lignes_chargees: 80,
      controle: { ...RAPPORT.controle, chargees_rejetees_doublons: 90, coherent: false },
    })
    afficher('/imports/7/rapport')
    expect(await screen.findByText(/Contrôle incohérent/)).toBeInTheDocument()
  })

  it("explique un import en échec", async () => {
    vi.spyOn(api, 'lireRapport').mockResolvedValue({
      ...RAPPORT, statut: 'ECHEC', nb_lignes_chargees: 0,
      controle: { applicable: false, lignes_lues: 100, chargees_rejetees_doublons: 10, coherent: null, nb_lignes_non_chargees: 90 },
    })
    afficher('/imports/7/rapport')
    expect(await screen.findByText(/90 lignes non chargées/)).toBeInTheDocument()
  })

  it('affiche une erreur si le rapport est introuvable', async () => {
    const { ErreurApi } = await import('../api/client.js')
    vi.spyOn(api, 'lireRapport').mockRejectedValue(new ErreurApi(404, 'Import introuvable.'))
    afficher('/imports/999/rapport')
    expect(await screen.findByText('Import introuvable.')).toBeInTheDocument()
  })
})
