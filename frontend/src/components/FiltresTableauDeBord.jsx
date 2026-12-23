// Filtres du tableau de bord (US-18) : période, région, site et cellule.
// Hiérarchiques et cumulables (RG-DSH-03) : une région restreint les sites proposés, un site les
// cellules. Une période inversée est refusée avec un message (RG-DSH-04). Les choix ne sont
// appliqués qu'au clic sur « Appliquer les filtres ».
import { useEffect, useState } from 'react'
import { lireLieux } from '../api/anomalies.js'

const styleChamp = {
  display: 'flex',
  flexDirection: 'column',
  gap: 6,
  flex: '1 1 150px',
  minWidth: 0,
  fontSize: 13,
  fontWeight: 600,
  color: 'var(--label)',
}

// appliques : filtres en cours au premier affichage. parDefaut : filtres remis par « Réinitialiser ».
export default function FiltresTableauDeBord({ appliques, parDefaut, onAppliquer }) {
  const [filtres, setFiltres] = useState(appliques)
  const [lieux, setLieux] = useState([]) // [{ region, sites: [{ code_site, cellules }] }]

  useEffect(() => {
    let actif = true
    // Sans les listes, le tableau de bord reste utilisable : seuls les choix de lieu manquent
    lireLieux()
      .then((liste) => actif && Array.isArray(liste) && setLieux(liste))
      .catch(() => {})
    return () => {
      actif = false
    }
  }, [])

  const regions = lieux.filter((r) => !filtres.region || r.region === filtres.region)
  const sites = regions.flatMap((r) => r.sites)
  const cellules = sites.filter((s) => !filtres.site || s.code_site === filtres.site).flatMap((s) => s.cellules)

  const changer = (champ) => (e) => {
    const valeur = e.target.value
    setFiltres((f) => ({
      ...f,
      [champ]: valeur,
      ...(champ === 'region' ? { site: '', cellule: '' } : {}),
      ...(champ === 'site' ? { cellule: '' } : {}),
    }))
  }

  const periodeInvalide = Boolean(filtres.debut && filtres.fin && filtres.debut > filtres.fin)

  const appliquer = (e) => {
    e.preventDefault()
    if (!periodeInvalide) onAppliquer(filtres)
  }

  const reinitialiser = () => {
    setFiltres(parDefaut)
    onAppliquer(parDefaut)
  }

  return (
    <form className="card" aria-label="Filtres du tableau de bord" onSubmit={appliquer} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
        <label style={styleChamp}>
          Du
          <input type="date" value={filtres.debut} onChange={changer('debut')} />
        </label>
        <label style={styleChamp}>
          Au
          <input type="date" value={filtres.fin} onChange={changer('fin')} />
        </label>
        <label style={styleChamp}>
          Région
          <select value={filtres.region} onChange={changer('region')}>
            <option value="">Toutes les régions</option>
            {lieux.map((r) => (
              <option key={r.region} value={r.region}>
                {r.region}
              </option>
            ))}
          </select>
        </label>
        <label style={styleChamp}>
          Site
          <select value={filtres.site} onChange={changer('site')}>
            <option value="">Tous les sites</option>
            {sites.map((s) => (
              <option key={s.code_site} value={s.code_site}>
                {s.code_site}
              </option>
            ))}
          </select>
        </label>
        <label style={styleChamp}>
          Cellule
          <select value={filtres.cellule} onChange={changer('cellule')}>
            <option value="">Toutes les cellules</option>
            {cellules.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
      </div>

      {periodeInvalide && (
        <p role="alert" style={{ margin: 0, color: 'var(--rose)', fontWeight: 600 }}>
          Période invalide : la date de fin doit être égale ou postérieure à la date de début.
        </p>
      )}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
        <button type="submit" className="btn" disabled={periodeInvalide} style={{ opacity: periodeInvalide ? 0.6 : 1 }}>
          Appliquer les filtres
        </button>
        <button type="button" className="btn2" onClick={reinitialiser}>
          Réinitialiser
        </button>
      </div>
    </form>
  )
}
