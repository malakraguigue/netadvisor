import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import Utilisateurs from './Utilisateurs.jsx'
import * as api from '../api/utilisateurs.js'

const ADMIN = {
  id_utilisateur: 1, nom_utilisateur: 'admin', nom_complet: 'Administrateur', role: 'ADMIN',
  actif: true, date_creation: '2026-01-01T10:00:00', derniere_connexion: null,
}
const NOUVEAU = { ...ADMIN, id_utilisateur: 2, nom_utilisateur: 'dkhayar', nom_complet: 'Dounia Khayar', role: 'ANALYSTE' }

describe('page Utilisateurs', () => {
  it('le compte créé apparaît dans la liste', async () => {
    const comptes = [ADMIN]
    vi.spyOn(api, 'listerUtilisateurs').mockImplementation(async () => [...comptes])
    vi.spyOn(api, 'creerUtilisateur').mockImplementation(async () => {
      comptes.unshift(NOUVEAU)
      return NOUVEAU
    })
    const user = userEvent.setup()
    render(<Utilisateurs />)
    const tableau = await screen.findByRole('table', { name: 'Liste des comptes' })
    expect(await within(tableau).findByText('admin')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Créer un compte' }))
    await user.type(screen.getByLabelText(/Nom complet/), 'Dounia Khayar')
    await user.type(screen.getByLabelText(/Identifiant/), 'dkhayar')
    await user.type(screen.getByLabelText(/Mot de passe initial/), 'Reseau2026')
    await user.click(screen.getByRole('button', { name: 'Créer le compte' }))

    expect(await within(tableau).findByText('dkhayar')).toBeInTheDocument()
    expect(within(tableau).getByText('Analyste réseau')).toBeInTheDocument()
    expect(screen.getByText('Le compte « dkhayar » a été créé.')).toBeInTheDocument()
  })

  it("affiche l'erreur si l'utilisateur n'est pas administrateur", async () => {
    const { ErreurApi } = await import('../api/client.js')
    vi.spyOn(api, 'listerUtilisateurs').mockRejectedValue(new ErreurApi(403, "Action réservée à l'administrateur."))
    render(<Utilisateurs />)
    expect(await screen.findByText("Action réservée à l'administrateur.")).toBeInTheDocument()
  })
})
