import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import Logo from './Logo'
import { BoutonMode } from './commun'
import { IconeNotifications, IconeRecherche } from './icons'
import { CLE_ROLE, entreesMenu, roles } from '../navigation'
import { CLE_JETON } from '../api/client.js'
import { useMode } from '../mode/modeContext'

export default function Layout() {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const { mode, basculer } = useMode()
  // TEMPORAIRE : le rôle viendra du jeton JWT avec US-01 / US-02
  const profil = roles[localStorage.getItem(CLE_ROLE)] ?? roles.analyste

  const seDeconnecter = () => {
    localStorage.removeItem(CLE_JETON)
    localStorage.removeItem(CLE_ROLE)
    navigate('/connexion')
  }

  return (
    <div className="structure">
      <nav className="menu" aria-label="Menu principal">
        <Link to={profil.accueil} className="menu-logo">
          <Logo clair />
        </Link>

        <div className="menu-liste">
          {entreesMenu.map(({ chemin, libelle, Icone, badge, aussi = [] }) => (
            <NavLink
              key={chemin}
              to={chemin}
              className={({ isActive }) =>
                isActive || aussi.some((c) => pathname.startsWith(c)) ? 'nav actif' : 'nav'
              }
            >
              <Icone />
              {libelle}
              {badge && <span className="nav-badge">{badge}</span>}
            </NavLink>
          ))}
        </div>

        <div className="menu-utilisateur">
          <span className="avatar" style={{ background: profil.fond, color: profil.texte }}>
            {profil.initiales}
          </span>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 2, flex: 1 }}>
            <span style={{ fontSize: 14, fontWeight: 600, color: '#FFFFFF' }}>{profil.nom}</span>
            <button type="button" className="deconnexion" onClick={seDeconnecter}>
              Se déconnecter
            </button>
          </div>
        </div>
      </nav>

      <div className="contenu">
        <header className="entete">
          <div className="recherche">
            <span>
              <IconeRecherche />
            </span>
            <input type="search" aria-label="Rechercher" placeholder="Rechercher une cellule, un site, une anomalie…" />
          </div>
          <div className="entete-actions">
            <span className="puce-donnees">Données à jour · 08:00</span>
            <Link to="/anomalies" className="ib" aria-label="Notifications : 3 anomalies critiques">
              <IconeNotifications />
              <span className="point-alerte" />
            </Link>
            <BoutonMode mode={mode} basculer={basculer} />
          </div>
        </header>

        <main className="page">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
