import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import Logo from './Logo'
import { BoutonMode } from './commun'
import { IconeNotifications, IconeRecherche } from './icons'
import { accueilDuRole, entreesMenu, initiales, roles } from '../navigation'
import useSuiviSession from '../hooks/useSuiviSession'
import useNombreAnomalies from '../hooks/useNombreAnomalies'
import AccesRefuse from './AccesRefuse'
import { peut, peutOuvrir } from '../droits'
import { fermerSession, lireSession } from '../session'
import { useMode } from '../mode/modeContext'

export default function Layout() {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const { mode, basculer } = useMode()
  useSuiviSession()
  // RouteProtegee garantit qu'une session existe ; le « ?? » couvre une fermeture entre-temps
  const utilisateur = lireSession()?.utilisateur ?? { nom_complet: '', role: 'ANALYSTE' }
  const role = roles[utilisateur.role] ?? roles.ANALYSTE
  const profil = { ...role, nom: utilisateur.nom_complet || role.nom, initiales: initiales(utilisateur.nom_complet) }

  // US-02 : le menu ne montre que les fonctions du rôle, et une adresse interdite
  // (tapée à la main ou gardée en favori) affiche « Accès non autorisé »
  const entreesVisibles = entreesMenu.filter(
    (e) => peut(utilisateur.role, e.droit) && !(e.cacheSi && peut(utilisateur.role, e.cacheSi)),
  )
  const autorise = peutOuvrir(utilisateur.role, pathname)
  const nbAnomalies = useNombreAnomalies(peut(utilisateur.role, 'anomalies'), pathname)

  const seDeconnecter = () => {
    fermerSession()
    navigate('/connexion', { replace: true })
  }

  return (
    <div className="structure">
      <nav className="menu" aria-label="Menu principal">
        <Link to={profil.accueil} className="menu-logo">
          <Logo clair />
        </Link>

        <div className="menu-liste">
          {entreesVisibles.map(({ chemin, libelle, Icone, badgeAnomalies, aussi = [] }) => (
            <NavLink
              key={chemin}
              to={chemin}
              className={({ isActive }) =>
                isActive || aussi.some((c) => pathname.startsWith(c)) ? 'nav actif' : 'nav'
              }
            >
              <Icone />
              {libelle}
              {badgeAnomalies && nbAnomalies > 0 && <span className="nav-badge">{nbAnomalies}</span>}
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
          {autorise ? <Outlet /> : <AccesRefuse accueil={accueilDuRole(utilisateur.role)} />}
        </main>
      </div>
    </div>
  )
}
