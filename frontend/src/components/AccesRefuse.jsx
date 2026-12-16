import { Link } from 'react-router-dom'
import { EnTetePage } from './commun'
import { IconeAttention } from './icons'

// Page affichée quand le rôle de l'utilisateur n'a pas accès à l'adresse demandée (US-02)
export default function AccesRefuse({ accueil }) {
  return (
    <>
      <EnTetePage titre="Accès non autorisé" sousTitre="Cette page n’est pas disponible pour votre rôle." />
      <section className="card" style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 12 }}>
        <IconeAttention />
        <p style={{ margin: 0, flex: '1 1 260px' }}>
          Si vous pensez avoir besoin de cet accès, contactez l’administrateur.
        </p>
        <Link to={accueil} className="btn">
          Revenir à mon espace
        </Link>
      </section>
    </>
  )
}
