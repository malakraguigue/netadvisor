import { IconeLune, IconeSoleil } from './icons'
import { gravites } from '../data/demo'

// Pastille colorée selon la gravité (Critique / Moyenne / Faible)
export function Pastille({ sev, children }) {
  const [fond, texte] = gravites[sev] ?? gravites.Faible
  return (
    <span className="pastille" style={{ background: fond, color: texte }}>
      {children ?? sev}
    </span>
  )
}

// Titre de page + sous-titre + boutons à droite
export function EnTetePage({ titre, sousTitre, children }) {
  return (
    <div className="page-titre">
      <div>
        <h1>{titre}</h1>
        {sousTitre && <p>{sousTitre}</p>}
      </div>
      {children && <div className="page-titre-actions">{children}</div>}
    </div>
  )
}

// Bouton à bascule du mode clair / sombre
export function BoutonMode({ mode, basculer }) {
  const libelle = mode === 'dark' ? 'Voir en mode clair' : 'Voir en mode sombre'
  return (
    <button type="button" className="ib" aria-label={libelle} title={libelle} onClick={basculer}>
      {mode === 'dark' ? <IconeSoleil /> : <IconeLune />}
    </button>
  )
}
