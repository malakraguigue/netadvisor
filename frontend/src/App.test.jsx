import { beforeEach, describe, expect, it } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App'
import ModeProvider from './mode/ModeProvider'

const afficher = (url) =>
  render(
    <ModeProvider>
      <MemoryRouter initialEntries={[url]}>
        <App />
      </MemoryRouter>
    </ModeProvider>,
  )

beforeEach(() => localStorage.clear())

describe('Routage et écrans du prototype', () => {
  it('redirige / vers la page de connexion', () => {
    afficher('/')
    expect(screen.getByRole('button', { name: 'Se connecter' })).toBeInTheDocument()
    expect(screen.getByLabelText('Identifiant')).toBeInTheDocument()
    expect(screen.getByLabelText('Mot de passe')).toBeInTheDocument()
  })

  it('affiche le menu avec les cinq entrées', () => {
    afficher('/tableau-de-bord')
    const menu = screen.getByRole('navigation', { name: 'Menu principal' })
    for (const libelle of ['Tableau de bord', 'Import et export', 'Anomalies', 'Recommandations', 'Administration']) {
      expect(menu).toHaveTextContent(libelle)
    }
  })

  it('envoie le responsable vers les recommandations', () => {
    afficher('/connexion')
    fireEvent.click(screen.getByRole('button', { name: 'Responsable' }))
    fireEvent.change(screen.getByLabelText('Identifiant'), { target: { value: 'test' } })
    fireEvent.change(screen.getByLabelText('Mot de passe'), { target: { value: 'test' } })
    fireEvent.click(screen.getByRole('button', { name: 'Se connecter' }))
    expect(screen.getByRole('heading', { name: 'Recommandations', level: 1 })).toBeInTheDocument()
    expect(screen.getByText('Responsable technique')).toBeInTheDocument()
  })

  it('bascule en mode sombre', () => {
    afficher('/tableau-de-bord')
    fireEvent.click(screen.getByRole('button', { name: 'Voir en mode sombre' }))
    expect(screen.getByRole('button', { name: 'Voir en mode clair' })).toBeInTheDocument()
    expect(localStorage.getItem('netadvisor_mode')).toBe('dark')
  })

  it('filtre les anomalies par gravité', () => {
    afficher('/anomalies')
    fireEvent.click(screen.getByRole('button', { name: 'Faibles · 12' }))
    expect(screen.getAllByRole('button', { name: /Voir le détail/ })).toHaveLength(1)
  })
})
