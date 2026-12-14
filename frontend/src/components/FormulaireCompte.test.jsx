import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import FormulaireCompte from './FormulaireCompte.jsx'
import * as api from '../api/utilisateurs.js'
import { ErreurApi } from '../api/client.js'

function afficher() {
  const onCree = vi.fn()
  render(<FormulaireCompte ouvert onFermer={() => {}} onCree={onCree} />)
  return { onCree, user: userEvent.setup() }
}

async function remplir(user, { nom = 'Dounia Khayar', identifiant = 'dkhayar', mdp = 'Reseau2026' } = {}) {
  if (nom) await user.type(screen.getByLabelText(/Nom complet/), nom)
  if (identifiant) await user.type(screen.getByLabelText(/Identifiant/), identifiant)
  if (mdp) await user.type(screen.getByLabelText(/Mot de passe initial/), mdp)
}

describe('FormulaireCompte', () => {
  it('envoie le compte et prévient la page', async () => {
    const creer = vi.spyOn(api, 'creerUtilisateur').mockResolvedValue({ id_utilisateur: 2, nom_utilisateur: 'dkhayar' })
    const { user, onCree } = afficher()
    await remplir(user)
    await user.click(screen.getByRole('button', { name: 'Créer le compte' }))
    expect(creer).toHaveBeenCalledWith({
      nom_complet: 'Dounia Khayar', nom_utilisateur: 'dkhayar', mot_de_passe: 'Reseau2026', role: 'ANALYSTE',
    })
    expect(onCree).toHaveBeenCalledWith({ id_utilisateur: 2, nom_utilisateur: 'dkhayar' })
  })

  it("n'envoie rien si le mot de passe est trop faible", async () => {
    const creer = vi.spyOn(api, 'creerUtilisateur')
    const { user } = afficher()
    await remplir(user, { mdp: 'reseau' })
    await user.click(screen.getByRole('button', { name: 'Créer le compte' }))
    expect(screen.getByText('Le mot de passe ne respecte pas les règles ci-dessous.')).toBeInTheDocument()
    expect(creer).not.toHaveBeenCalled()
  })

  it("affiche le message du serveur sous l'identifiant quand il est déjà pris", async () => {
    const message = 'Cet identifiant est déjà utilisé. Choisissez-en un autre.'
    vi.spyOn(api, 'creerUtilisateur').mockRejectedValue(new ErreurApi(409, message))
    const { user, onCree } = afficher()
    await remplir(user, { identifiant: 'admin' })
    await user.click(screen.getByRole('button', { name: 'Créer le compte' }))
    expect(await screen.findByText(message)).toBeInTheDocument()
    expect(screen.getByLabelText(/Identifiant/)).toHaveAttribute('aria-invalid', 'true')
    expect(onCree).not.toHaveBeenCalled()
  })

  it('affiche les erreurs par champ renvoyées par le serveur (422)', async () => {
    vi.spyOn(api, 'creerUtilisateur').mockRejectedValue(
      new ErreurApi(422, 'Certaines informations sont invalides.', { role: 'Rôle inconnu.' }),
    )
    const { user } = afficher()
    await remplir(user)
    await user.click(screen.getByRole('button', { name: 'Créer le compte' }))
    expect(await screen.findByText('Rôle inconnu.')).toBeInTheDocument()
  })
})
