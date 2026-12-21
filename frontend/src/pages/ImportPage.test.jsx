import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import ImportPage from './ImportPage'
import * as api from '../api/imports.js'
import * as envoiApi from '../api/envoiImport.js'
import * as exportsApi from '../api/exports.js'
import { ouvrirSession } from '../session'
import { COLONNES_CSV } from '../utils/fichierCsv'

const fauxJeton = (role) => {
  const maintenant = Math.floor(Date.now() / 1000)
  return `x.${btoa(JSON.stringify({ sub: '1', role, iat: maintenant, exp: maintenant + 1800 }))}.y`
}
const connecte = (role) =>
  ouvrirSession({ jeton: fauxJeton(role), utilisateur: { id_utilisateur: 1, nom_utilisateur: 't', nom_complet: 'Test', role } })

const afficher = () =>
  render(
    <MemoryRouter>
      <ImportPage />
    </MemoryRouter>,
  )

const ENTETE = COLONNES_CSV.join(';')
const csv = (contenu, nom = 'kpi_reseau.csv') => new File([contenu], nom, { type: 'text/csv' })
const choisir = (fichier) => fireEvent.change(screen.getByLabelText('Choisir un fichier CSV'), { target: { files: [fichier] } })

const RAPPORT = {
  id_import: 42, nom_fichier: 'kpi_reseau.csv', statut: 'PARTIEL', libelle_statut: 'Partiel (lignes rejetées)',
  nb_lignes_lues: 100, nb_lignes_chargees: 90, nb_lignes_rejetees: 6, nb_lignes_corrigees: 0,
  nb_doublons: 4, nb_valeurs_manquantes: 12, message_erreur: null,
}

beforeEach(() => {
  localStorage.clear()
  vi.restoreAllMocks()
  // Carte d'export en bas de la page (US-09) : testée dans ExportDonnees.test.jsx
  vi.spyOn(exportsApi, 'lireValeursDesFiltres').mockResolvedValue({ regions: [], sites: [], cellules: [] })
})

describe('Import d’un fichier CSV (US-06)', () => {
  it('réserve l’import à l’analyste et à l’administrateur', () => {
    connecte('RESPONSABLE')
    afficher()
    expect(screen.getByText(/réservé à l’analyste et à l’administrateur/)).toBeInTheDocument()
    expect(screen.queryByLabelText('Choisir un fichier CSV')).not.toBeInTheDocument()
  })

  it('bloque un fichier sans les colonnes attendues', async () => {
    connecte('ANALYSTE')
    afficher()
    choisir(csv('date_mesure;code_cellule\n2026-12-01 08:00;C001\n'))
    const controles = await screen.findByRole('list', { name: 'Contrôles du fichier' })
    expect(await within(controles).findByText('Colonnes manquantes : site, region, trafic, taux_coupure, debit, latence, disponibilite')).toBeInTheDocument()
    expect(screen.getByText(/^Format attendu/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Lancer le traitement' })).toBeDisabled()
  })

  it('bloque un fichier qui n’est pas un CSV', async () => {
    connecte('ANALYSTE')
    afficher()
    choisir(csv('a;b', 'kpi.xlsx'))
    expect(await screen.findByText('Le fichier doit avoir l’extension .csv')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Lancer le traitement' })).toBeDisabled()
  })

  it('envoie le fichier, suit la progression puis affiche le résultat et le lien vers le rapport', async () => {
    connecte('ANALYSTE')
    const envoi = vi.spyOn(envoiApi, 'envoyerFichier').mockResolvedValue({ id_import: 42, statut: 'EN_COURS' })
    vi.spyOn(envoiApi, 'lireProgression')
      .mockResolvedValueOnce({ id_import: 42, statut: 'EN_COURS', etape: 'nettoyage' })
      .mockResolvedValue({ id_import: 42, statut: 'PARTIEL', etape: null })
    vi.spyOn(api, 'lireRapport').mockResolvedValue(RAPPORT)
    afficher()

    const fichier = csv(`${ENTETE}\n2026-12-01 08:00;C001;S001;Tanger;1;1;1;1;99\n`)
    choisir(fichier)
    expect(await screen.findByText(`${COLONNES_CSV.length} colonnes attendues présentes`)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Lancer le traitement' }))

    expect(await screen.findByText(/Nettoyage et contrôle des valeurs/, { selector: '[role=status]' }, { timeout: 3000 })).toBeInTheDocument()
    expect(await screen.findByText('Partiel (lignes rejetées)', {}, { timeout: 4000 })).toBeInTheDocument()
    expect(envoi).toHaveBeenCalledWith(fichier)
    expect(screen.getByText('Lignes chargées').nextSibling).toHaveTextContent('90')
    expect(screen.getByRole('link', { name: 'Voir le rapport de qualité' })).toHaveAttribute('href', '/imports/42/rapport')
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100')
  })

  it('affiche le refus de l’API (par exemple un rôle non autorisé)', async () => {
    connecte('ANALYSTE')
    vi.spyOn(envoiApi, 'envoyerFichier').mockRejectedValue(new Error('Votre rôle ne permet pas cette action.'))
    afficher()
    choisir(csv(`${ENTETE}\n2026-12-01 08:00;C001;S001;Tanger;1;1;1;1;99\n`))
    fireEvent.click(await screen.findByRole('button', { name: 'Lancer le traitement' }))
    await screen.findByText(`${COLONNES_CSV.length} colonnes attendues présentes`)
    fireEvent.click(screen.getByRole('button', { name: 'Lancer le traitement' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Votre rôle ne permet pas cette action.')
  })
})
