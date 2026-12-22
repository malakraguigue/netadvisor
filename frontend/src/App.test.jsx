import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App'
import * as apiImports from './api/imports.js'
import ModeProvider from './mode/ModeProvider'
import { DUREE_INACTIVITE_MS, ouvrirSession } from './session'

const afficher = (url) =>
  render(
    <ModeProvider>
      <MemoryRouter initialEntries={[url]}>
        <App />
      </MemoryRouter>
    </ModeProvider>,
  )

// Faux jeton JWT (seul son contenu est lu par le front ; la signature est vérifiée par l'API)
const fauxJeton = (role, minutes = 30) => {
  const maintenant = Math.floor(Date.now() / 1000)
  const contenu = btoa(JSON.stringify({ sub: '1', role, iat: maintenant, exp: maintenant + minutes * 60 }))
  return `eyJhbGciOiJIUzI1NiJ9.${contenu}.signature`
}

const utilisateurs = {
  ADMIN: { id_utilisateur: 1, nom_utilisateur: 'admin', nom_complet: 'Administrateur', role: 'ADMIN' },
  ANALYSTE: { id_utilisateur: 2, nom_utilisateur: 'dkhayar', nom_complet: 'Dounia Khayar', role: 'ANALYSTE' },
  RESPONSABLE: { id_utilisateur: 3, nom_utilisateur: 'mraguigue', nom_complet: 'Malak Raguigue', role: 'RESPONSABLE' },
}

const connecte = (role = 'ANALYSTE') => ouvrirSession({ jeton: fauxJeton(role), utilisateur: utilisateurs[role] })

// Réponse simulée de l'API pour fetch
const reponseApi = (statut, corps) =>
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(corps), { status: statut, headers: { 'Content-Type': 'application/json' } }),
  )

const remplirEtEnvoyer = (identifiant, motDePasse) => {
  fireEvent.change(screen.getByLabelText('Identifiant'), { target: { value: identifiant } })
  fireEvent.change(screen.getByLabelText('Mot de passe'), { target: { value: motDePasse } })
  fireEvent.click(screen.getByRole('button', { name: 'Se connecter' }))
}

beforeEach(() => localStorage.clear())
afterEach(() => vi.useRealTimers())

describe('Connexion (US-01)', () => {
  it('redirige / vers la page de connexion', () => {
    afficher('/')
    expect(screen.getByRole('button', { name: 'Se connecter' })).toBeInTheDocument()
    expect(screen.getByLabelText('Identifiant')).toBeInTheDocument()
    expect(screen.getByLabelText('Mot de passe')).toBeInTheDocument()
  })

  it('renvoie vers la connexion toute page demandée sans session', () => {
    afficher('/tableau-de-bord')
    expect(screen.getByRole('heading', { name: 'Connexion' })).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: 'Menu principal' })).not.toBeInTheDocument()
  })

  it('envoie un compte actif vers l’écran de son rôle', async () => {
    const appel = reponseApi(200, { jeton: fauxJeton('RESPONSABLE'), type: 'bearer', expire_dans: 1800, utilisateur: utilisateurs.RESPONSABLE })
    afficher('/connexion')
    remplirEtEnvoyer('mraguigue', 'Reseau2026')
    expect(await screen.findByRole('heading', { name: 'Recommandations', level: 1 })).toBeInTheDocument()
    expect(screen.getByText('Malak Raguigue')).toBeInTheDocument()
    expect(appel).toHaveBeenCalledWith('/api/auth/login', expect.objectContaining({ method: 'POST' }))
    expect(JSON.parse(appel.mock.calls[0][1].body)).toEqual({ nom_utilisateur: 'mraguigue', mot_de_passe: 'Reseau2026' })
  })

  it('affiche le message de l’API pour des identifiants incorrects et reste sur la connexion', async () => {
    reponseApi(401, { detail: 'Identifiant ou mot de passe incorrect.' })
    afficher('/connexion')
    remplirEtEnvoyer('personne', 'Mauvais2026')
    expect(await screen.findByRole('alert')).toHaveTextContent('Identifiant ou mot de passe incorrect.')
    expect(screen.getByLabelText('Mot de passe')).toHaveValue('')
    expect(localStorage.getItem('netadvisor_jeton')).toBeNull()
  })

  it('refuse un compte désactivé', async () => {
    reponseApi(403, { detail: 'Ce compte est désactivé. Contactez l’administrateur.' })
    afficher('/connexion')
    remplirEtEnvoyer('ancien', 'Reseau2026')
    expect(await screen.findByRole('alert')).toHaveTextContent('Ce compte est désactivé.')
  })

  it('ferme la session après 30 minutes d’inactivité', () => {
    connecte()
    localStorage.setItem('netadvisor_activite', String(Date.now() - DUREE_INACTIVITE_MS - 1000))
    afficher('/tableau-de-bord')
    expect(screen.getByRole('heading', { name: 'Connexion' })).toBeInTheDocument()
    expect(localStorage.getItem('netadvisor_jeton')).toBeNull()
  })

  it('revient à la connexion avec un message quand la session expire pendant l’utilisation', () => {
    vi.useFakeTimers()
    connecte()
    afficher('/tableau-de-bord')
    expect(screen.getByRole('navigation', { name: 'Menu principal' })).toBeInTheDocument()
    act(() => vi.advanceTimersByTime(DUREE_INACTIVITE_MS + 60 * 1000))
    expect(screen.getByRole('status')).toHaveTextContent('Votre session a expiré')
  })

  it('se déconnecte et efface la session', () => {
    connecte()
    afficher('/tableau-de-bord')
    fireEvent.click(screen.getByRole('button', { name: 'Se déconnecter' }))
    expect(screen.getByRole('heading', { name: 'Connexion' })).toBeInTheDocument()
    expect(localStorage.getItem('netadvisor_jeton')).toBeNull()
  })
})

describe('Écrans du prototype (connecté)', () => {
  beforeEach(() => connecte())

  it('affiche le nom du compte dans le menu', () => {
    afficher('/tableau-de-bord')
    const menu = screen.getByRole('navigation', { name: 'Menu principal' })
    expect(menu).toHaveTextContent('Dounia Khayar')
    expect(menu).toHaveTextContent('DK')
  })

  it('bascule en mode sombre', () => {
    afficher('/tableau-de-bord')
    fireEvent.click(screen.getByRole('button', { name: 'Voir en mode sombre' }))
    expect(screen.getByRole('button', { name: 'Voir en mode clair' })).toBeInTheDocument()
    expect(localStorage.getItem('netadvisor_mode')).toBe('dark')
  })
})

describe('Accès selon le rôle (US-02)', () => {
  const entreesDuMenu = () =>
    within(screen.getByRole('navigation', { name: 'Menu principal' }))
      .getAllByRole('link')
      .map((lien) => lien.textContent.replace(/\d+$/, '').trim())
      .filter((texte) => texte && texte !== 'netadvisor')

  it('montre tout le menu à l’administrateur', () => {
    connecte('ADMIN')
    afficher('/administration')
    expect(entreesDuMenu()).toEqual(['Tableau de bord', 'Import et export', 'Anomalies', 'Recommandations', 'Administration'])
  })

  it('cache l’administration à l’analyste', () => {
    connecte('ANALYSTE')
    afficher('/tableau-de-bord')
    expect(entreesDuMenu()).toEqual(['Tableau de bord', 'Import et export', 'Anomalies', 'Recommandations'])
  })

  it('cache l’import et l’administration au responsable, mais lui montre l’historique', () => {
    connecte('RESPONSABLE')
    afficher('/recommandations')
    expect(entreesDuMenu()).toEqual(['Tableau de bord', 'Historique des imports', 'Anomalies', 'Recommandations'])
  })

  it.each([
    ['ANALYSTE', '/utilisateurs'],
    ['ANALYSTE', '/administration'],
    ['RESPONSABLE', '/import'],
    ['RESPONSABLE', '/administration'],
  ])('refuse à %s l’adresse %s tapée à la main', (role, adresse) => {
    connecte(role)
    afficher(adresse)
    expect(screen.getByRole('heading', { name: 'Accès non autorisé', level: 1 })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Revenir à mon espace' })).toHaveAttribute(
      'href',
      role === 'ANALYSTE' ? '/tableau-de-bord' : '/recommandations',
    )
  })

  // Règles de gestion : historique des imports et rapports de qualité en lecture pour le responsable
  it('laisse le responsable consulter l’historique et le rapport de qualité', async () => {
    vi.spyOn(apiImports, 'listerImports').mockResolvedValue([
      {
        id_import: 7, nom_fichier: 'kpi_decembre.csv', date_import: '2026-12-14T09:30:00', statut: 'REUSSI',
        libelle_statut: 'Réussi', importe_par: 'Dounia Khayar', nb_lignes_lues: 50, nb_lignes_chargees: 50,
        nb_lignes_rejetees: 0,
      },
    ])
    vi.spyOn(apiImports, 'lireRapport').mockResolvedValue({
      id_import: 7, nom_fichier: 'kpi_decembre.csv', date_import: '2026-12-14T09:30:00', statut: 'REUSSI',
      libelle_statut: 'Réussi', importe_par: 'Dounia Khayar', nb_lignes_lues: 50, nb_lignes_chargees: 50,
      nb_lignes_rejetees: 0, nb_lignes_corrigees: 0, nb_doublons: 0, nb_valeurs_manquantes: 0,
      colonnes_ignorees: null, message_erreur: null,
      controle: { applicable: true, lignes_lues: 50, chargees_rejetees_doublons: 50, coherent: true, nb_lignes_non_chargees: 0 },
    })
    vi.spyOn(apiImports, 'listerRejets').mockResolvedValue([])
    connecte('RESPONSABLE')
    afficher('/imports')
    expect(screen.getByRole('heading', { name: 'Historique des imports', level: 1 })).toBeInTheDocument()
    fireEvent.click(await screen.findByRole('link', { name: 'Rapport de kpi_decembre.csv' }))
    expect(await screen.findByRole('heading', { name: 'Rapport de qualité', level: 1 })).toBeInTheDocument()
    expect(screen.getByText(/kpi_decembre\.csv · importé le/)).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Accès non autorisé' })).not.toBeInTheDocument()
  })

  it('ne montre au responsable ni le formulaire d’import ni l’export', () => {
    connecte('RESPONSABLE')
    afficher('/imports')
    const menu = within(screen.getByRole('navigation', { name: 'Menu principal' }))
    expect(menu.queryByRole('link', { name: /Import et export/ })).not.toBeInTheDocument()
    expect(menu.getByRole('link', { name: /Historique des imports/ })).toHaveAttribute('href', '/imports')
    expect(screen.queryByRole('button', { name: /Exporter/ })).not.toBeInTheDocument()
  })

  it('garde une seule entrée « Import et export » pour l’analyste, qui couvre l’historique', () => {
    connecte('ANALYSTE')
    afficher('/imports')
    expect(entreesDuMenu()).not.toContain('Historique des imports')
    expect(screen.getByRole('link', { name: /Import et export/ })).toHaveClass('actif')
  })

  it('laisse l’analyste ouvrir l’import', () => {
    connecte('ANALYSTE')
    afficher('/import')
    expect(screen.getByRole('heading', { name: 'Import des données', level: 1 })).toBeInTheDocument()
  })
})
