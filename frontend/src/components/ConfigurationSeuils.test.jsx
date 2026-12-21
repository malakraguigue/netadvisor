import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ErreurApi } from '../api/client.js'
import * as api from '../api/seuils.js'
import ConfigurationSeuils from './ConfigurationSeuils.jsx'

const seuil = (id, indicateur, operateur, valeur, gravite, actif = true) => ({
  id_seuil: id, indicateur, operateur, valeur, gravite, actif,
})
const SEUILS = [
  seuil(1, 'TAUX_COUPURE', '>', 2, 'FAIBLE'),
  seuil(2, 'TAUX_COUPURE', '>', 3, 'MOYENNE'),
  seuil(3, 'TAUX_COUPURE', '>', 5, 'CRITIQUE'),
  seuil(4, 'DEBIT', '<', 10, 'MOYENNE'),
]
const PARAMETRES = [
  { code: 'BAISSE_DEBIT_PCT', libelle: 'Baisse du débit par rapport à la moyenne (%)', valeur: 40, date_maj: '2026-12-01T00:00:00' },
  { code: 'NB_JOURS_HISTORIQUE', libelle: 'Nombre de jours de l’historique (même cellule)', valeur: 7, date_maj: '2026-12-01T00:00:00' },
]

beforeEach(() => {
  vi.restoreAllMocks()
  vi.spyOn(api, 'listerSeuils').mockResolvedValue(SEUILS.map((s) => ({ ...s })))
  vi.spyOn(api, 'listerParametres').mockResolvedValue(PARAMETRES.map((p) => ({ ...p })))
})

const bloc = async (nom) => screen.findByRole('group', { name: nom })

describe('Configurer les seuils d’alerte (US-22)', () => {
  it('affiche les seuils enregistrés par indicateur, du moins grave au plus grave', async () => {
    render(<ConfigurationSeuils />)
    const coupure = await bloc('Taux de coupure d’appels')
    expect(within(coupure).getByLabelText('Valeur Taux de coupure d’appels faible')).toHaveValue(2)
    expect(within(coupure).getByLabelText('Valeur Taux de coupure d’appels critique')).toHaveValue(5)
    // Débit : l'alerte se déclenche quand il baisse, seuls < et <= sont proposés
    const operateurs = within(await bloc('Débit moyen')).getByLabelText('Opérateur Débit moyen moyenne')
    expect([...operateurs.options].map((o) => o.value)).toEqual(['<', '<='])
  })

  it('enregistre la nouvelle valeur d’un seuil', async () => {
    const appel = vi.spyOn(api, 'modifierSeuil').mockResolvedValue(seuil(1, 'TAUX_COUPURE', '>', 2.5, 'FAIBLE'))
    const user = userEvent.setup()
    render(<ConfigurationSeuils />)
    const champ = within(await bloc('Taux de coupure d’appels')).getByLabelText('Valeur Taux de coupure d’appels faible')
    const ligne = champ.parentElement
    expect(within(ligne).getByRole('button', { name: 'Enregistrer' })).toBeDisabled()
    await user.clear(champ)
    await user.type(champ, '2.5')
    await user.click(within(ligne).getByRole('button', { name: 'Enregistrer' }))
    expect(appel).toHaveBeenCalledWith(1, { operateur: '>', valeur: 2.5 })
    expect(await screen.findByRole('status')).toHaveTextContent('Seuil Taux de coupure d’appels faible enregistré.')
  })

  it('affiche le refus de l’API et garde la valeur enregistrée', async () => {
    vi.spyOn(api, 'modifierSeuil').mockRejectedValue(
      new ErreurApi(409, 'Le seuil moyenne (3) doit être plus loin que le seuil faible (4).'),
    )
    const user = userEvent.setup()
    render(<ConfigurationSeuils />)
    const champ = within(await bloc('Taux de coupure d’appels')).getByLabelText('Valeur Taux de coupure d’appels faible')
    await user.clear(champ)
    await user.type(champ, '4')
    await user.click(within(champ.parentElement).getByRole('button', { name: 'Enregistrer' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('doit être plus loin')
  })

  it('désactive puis réactive un seuil', async () => {
    const appel = vi
      .spyOn(api, 'modifierSeuil')
      .mockResolvedValueOnce(seuil(3, 'TAUX_COUPURE', '>', 5, 'CRITIQUE', false))
      .mockResolvedValueOnce(seuil(3, 'TAUX_COUPURE', '>', 5, 'CRITIQUE', true))
    const user = userEvent.setup()
    render(<ConfigurationSeuils />)
    const ligne = () =>
      within(screen.getByRole('group', { name: 'Taux de coupure d’appels' })).getByLabelText(
        'Valeur Taux de coupure d’appels critique',
      ).parentElement
    await bloc('Taux de coupure d’appels')
    await user.click(within(ligne()).getByRole('button', { name: 'Désactiver' }))
    expect(appel).toHaveBeenLastCalledWith(3, { actif: false })
    expect(await within(ligne()).findByText('Désactivé')).toBeInTheDocument()
    await user.click(within(ligne()).getByRole('button', { name: 'Réactiver' }))
    expect(appel).toHaveBeenLastCalledWith(3, { actif: true })
    expect(await screen.findByRole('status')).toHaveTextContent('réactivé')
  })

  it('ajoute un seuil', async () => {
    const appel = vi.spyOn(api, 'creerSeuil').mockResolvedValue(seuil(8, 'LATENCE', '>', 150, 'CRITIQUE'))
    const user = userEvent.setup()
    render(<ConfigurationSeuils />)
    const formulaire = await screen.findByRole('form', { name: 'Ajouter un seuil' })
    await user.selectOptions(within(formulaire).getByLabelText('Indicateur'), 'LATENCE')
    await user.type(within(formulaire).getByLabelText('Valeur'), '150')
    await user.selectOptions(within(formulaire).getByLabelText('Gravité'), 'CRITIQUE')
    await user.click(within(formulaire).getByRole('button', { name: 'Ajouter' }))
    expect(appel).toHaveBeenCalledWith({ indicateur: 'LATENCE', operateur: '>', valeur: 150, gravite: 'CRITIQUE' })
    expect(within(await bloc('Latence')).getByLabelText('Valeur Latence critique')).toHaveValue(150)
  })

  it('le sens proposé suit l’indicateur choisi', async () => {
    const user = userEvent.setup()
    render(<ConfigurationSeuils />)
    const formulaire = await screen.findByRole('form', { name: 'Ajouter un seuil' })
    await user.selectOptions(within(formulaire).getByLabelText('Indicateur'), 'DISPONIBILITE')
    expect(within(formulaire).getByLabelText('Opérateur')).toHaveValue('<')
  })

  it('modifie un paramètre de l’écart à l’historique', async () => {
    const appel = vi.spyOn(api, 'modifierParametre').mockResolvedValue({ ...PARAMETRES[1], valeur: 14 })
    const user = userEvent.setup()
    render(<ConfigurationSeuils />)
    const historique = await bloc('Écart à l’historique')
    const champ = within(historique).getByLabelText('Nombre de jours de l’historique (même cellule)')
    await user.clear(champ)
    await user.type(champ, '14')
    await user.click(within(champ.parentElement).getByRole('button', { name: 'Enregistrer' }))
    expect(appel).toHaveBeenCalledWith('NB_JOURS_HISTORIQUE', 14)
    expect(await screen.findByRole('status')).toHaveTextContent('enregistré')
  })

  it('affiche l’erreur si l’API refuse l’accès', async () => {
    api.listerSeuils.mockRejectedValue(new ErreurApi(403, 'Votre rôle ne permet pas cette action.'))
    render(<ConfigurationSeuils />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Votre rôle ne permet pas cette action.')
  })
})
