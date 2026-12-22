// Filtres de la liste des anomalies actives (US-26) : période de la mesure, région, site, cellule,
// indicateur et type de détection. Les choix ne sont appliqués qu'au clic sur « Filtrer ».
import { useEffect, useState } from 'react'
import { lireLieux } from '../api/anomalies.js'
import { AUCUN_FILTRE, INDICATEURS, TYPES_DETECTION } from '../libellesAnomalies'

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

export default function FiltresAnomalies({ appliques, onAppliquer }) {
  const [filtres, setFiltres] = useState(appliques)
  const [lieux, setLieux] = useState([]) // [{ region, sites: [{ code_site, cellules }] }]

  useEffect(() => {
    let actif = true
    // Sans les listes, la page reste utilisable : seuls les choix de lieu manquent
    lireLieux()
      .then((liste) => actif && Array.isArray(liste) && setLieux(liste))
      .catch(() => {})
    return () => {
      actif = false
    }
  }, [])

  // Listes en cascade : les sites de la région choisie, les cellules du site (ou de la région)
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

  const periodeInvalide = filtres.debut && filtres.fin && filtres.debut > filtres.fin

  const appliquer = (e) => {
    e.preventDefault()
    if (!periodeInvalide) onAppliquer(filtres)
  }

  const reinitialiser = () => {
    setFiltres(AUCUN_FILTRE)
    onAppliquer(AUCUN_FILTRE)
  }

  return (
    <form className="card" aria-label="Filtres des anomalies" onSubmit={appliquer} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
        <label style={styleChamp}>
          Mesures du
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
        <label style={styleChamp}>
          Indicateur
          <select value={filtres.indicateur} onChange={changer('indicateur')}>
            <option value="">Tous les indicateurs</option>
            {Object.entries(INDICATEURS).map(([code, [libelle]]) => (
              <option key={code} value={code}>
                {libelle}
              </option>
            ))}
          </select>
        </label>
        <label style={styleChamp}>
          Type de détection
          <select value={filtres.type_detection} onChange={changer('type_detection')}>
            <option value="">Tous les types</option>
            {Object.entries(TYPES_DETECTION).map(([code, libelle]) => (
              <option key={code} value={code}>
                {libelle}
              </option>
            ))}
          </select>
        </label>
      </div>

      {periodeInvalide && (
        <p role="alert" style={{ margin: 0, color: 'var(--rose)', fontWeight: 600 }}>
          La date de début doit être antérieure ou égale à la date de fin.
        </p>
      )}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
        <button type="submit" className="btn" disabled={Boolean(periodeInvalide)} style={{ opacity: periodeInvalide ? 0.6 : 1 }}>
          Filtrer
        </button>
        <button type="button" className="btn2" onClick={reinitialiser}>
          Réinitialiser
        </button>
      </div>
    </form>
  )
}
