import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as apiComptes from '../api/comptes.js'
import { ErreurApi } from '../api/client.js'
import * as apiUtilisateurs from '../api/utilisateurs.js'
import { ouvrirSession } from '../session'
import GestionComptes from './GestionComptes.jsx'

const compte = (id, nom, role, actif = true) => ({
  id_utilisateur: id, nom_utilisateur: nom, nom_complet: nom.toUpperCase(), role, actif,
  date_creation: '2026-12-01T09:00:00', derniere_connexion: null,
})
const ADMIN = compte(1, 'admin', 'ADMIN')
const DOUNIA = compte(2, 'dkhayar', 'ANALYSTE')
const ANCIEN = compte(3, 'ancien', 'RESPONSABLE', false)

// Faux jeton de l'administrateur connecté (id 1) : seul son contenu est lu par le front
const fauxJeton = () => {
  const maintenant = Math.floor(Date.now() / 1000)
  return `x.${btoa(JSON.stringify({ sub: '1', role: 'ADMIN', iat: maintenant, exp: maintenant + 1800 }))}.s`
}

const afficher = () =>
  render(
    <MemoryRouter>
      <GestionComptes />
    </MemoryRouter>,
  )

const ligne = async (identifiant) => {
  const tableau = await screen.findByRole('table', { name: 'Comptes utilisateurs' })
  return (await within(tableau).findByText(identifiant)).closest('tr')
}

beforeEach(() => {
  localStorage.clear()
  vi.restoreAllMocks()
  ouvrirSession({ jeton: fauxJeton(), utilisateur: { ...ADMIN } })
  vi.spyOn(apiUtilisateurs, 'listerUtilisateurs').mockResolvedValue([ADMIN, DOUNIA, ANCIEN])
})

describe('Modifier ou désactiver un compte (US-04)', () => {
  it('affiche les vrais comptes avec leur rôle et leur statut', async () => {
    afficher()
    const dounia = await ligne('dkhayar')
    expect(within(dounia).getByText('Analyste réseau')).toBeInTheDocument()
    expect(within(dounia).getByText('Actif')).toBeInTheDocument()
    expect(within(await ligne('ancien')).getByText('Désactivé')).toBeInTheDocument()
  })

  it('modifie le nom et le rôle d’un compte', async () => {
    const appel = vi
      .spyOn(apiComptes, 'modifierCompte')
      .mockResolvedValue({ ...DOUNIA, nom_complet: 'Dounia Khayar', role: 'RESPONSABLE' })
    const user = userEvent.setup()
    afficher()
    await user.click(within(await ligne('dkhayar')).getByRole('button', { name: 'Modifier dkhayar' }))
    const formulaire = screen.getByRole('dialog', { name: 'Modifier le compte dkhayar' })
    const nom = within(formulaire).getByLabelText('Nom complet')
    await user.clear(nom)
    await user.type(nom, 'Dounia Khayar')
    await user.selectOptions(within(formulaire).getByLabelText('Rôle'), 'RESPONSABLE')
    await user.click(within(formulaire).getByRole('button', { name: 'Enregistrer' }))

    expect(appel).toHaveBeenCalledWith(2, { nom_complet: 'Dounia Khayar', role: 'RESPONSABLE' })
    expect(await screen.findByRole('status')).toHaveTextContent('Le compte « dkhayar » a été modifié.')
    const dounia = await ligne('dkhayar')
    expect(within(dounia).getByText('Dounia Khayar')).toBeInTheDocument()
    expect(within(dounia).getByText('Responsable technique')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('demande une confirmation avant de désactiver', async () => {
    const appel = vi.spyOn(apiComptes, 'modifierCompte').mockResolvedValue({ ...DOUNIA, actif: false })
    const user = userEvent.setup()
    afficher()
    await user.click(within(await ligne('dkhayar')).getByRole('button', { name: 'Désactiver dkhayar' }))
    const boite = screen.getByRole('dialog', { name: 'Désactiver le compte dkhayar' })
    expect(boite).toHaveTextContent('ne pourra plus se connecter')

    await user.click(within(boite).getByRole('button', { name: 'Annuler' }))
    expect(appel).not.toHaveBeenCalled()

    await user.click(within(await ligne('dkhayar')).getByRole('button', { name: 'Désactiver dkhayar' }))
    await user.click(screen.getByRole('button', { name: 'Confirmer la désactivation' }))
    expect(appel).toHaveBeenCalledWith(2, { actif: false })
    expect(await screen.findByRole('status')).toHaveTextContent('Le compte « dkhayar » a été désactivé.')
    const dounia = await ligne('dkhayar')
    expect(within(dounia).getByText('Désactivé')).toBeInTheDocument()
    expect(within(dounia).getByRole('button', { name: 'Réactiver dkhayar' })).toBeInTheDocument()
  })

  it('réactive un compte désactivé', async () => {
    const appel = vi.spyOn(apiComptes, 'modifierCompte').mockResolvedValue({ ...ANCIEN, actif: true })
    const user = userEvent.setup()
    afficher()
    await user.click(within(await ligne('ancien')).getByRole('button', { name: 'Réactiver ancien' }))
    expect(appel).toHaveBeenCalledWith(3, { actif: true })
    expect(within(await ligne('ancien')).getByText('Actif')).toBeInTheDocument()
  })

  it('ne propose pas à l’administrateur de se désactiver ni de changer son rôle', async () => {
    const user = userEvent.setup()
    afficher()
    const moi = await ligne('admin')
    expect(within(moi).getByText('(vous)')).toBeInTheDocument()
    expect(within(moi).queryByRole('button', { name: 'Désactiver admin' })).not.toBeInTheDocument()
    await user.click(within(moi).getByRole('button', { name: 'Modifier admin' }))
    expect(screen.getByLabelText('Rôle')).toBeDisabled()
  })

  it('affiche le refus de l’API', async () => {
    vi.spyOn(apiComptes, 'modifierCompte').mockRejectedValue(
      new ErreurApi(409, 'Il doit rester au moins un administrateur actif.'),
    )
    const user = userEvent.setup()
    afficher()
    await user.click(within(await ligne('dkhayar')).getByRole('button', { name: 'Désactiver dkhayar' }))
    await user.click(screen.getByRole('button', { name: 'Confirmer la désactivation' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Il doit rester au moins un administrateur actif.')
    expect(within(await ligne('dkhayar')).getByText('Actif')).toBeInTheDocument()
  })
})
