// Export des données traitées en CSV (US-09), avec les filtres période, région, site et cellule.
import { useEffect, useState } from 'react'
import { exporterDonnees, lireValeursDesFiltres } from '../api/exports.js'
import { IconeExport } from './icons'

const AUCUN_FILTRE = { date_debut: '', date_fin: '', region: '', site: '', cellule: '' }
const VALEURS_VIDES = { regions: [], sites: [], cellules: [] }

const styleChamp = { display: 'flex', flexDirection: 'column', gap: 6, flex: '1 1 160px', minWidth: 0, fontSize: 13, fontWeight: 600, color: 'var(--label)' }

export default function ExportDonnees() {
  const [filtres, setFiltres] = useState(AUCUN_FILTRE)
  const [valeurs, setValeurs] = useState(VALEURS_VIDES)
  const [enCours, setEnCours] = useState(false)
  const [message, setMessage] = useState(null) // { type: 'erreur' | 'succes', texte }

  useEffect(() => {
    let actif = true
    lireValeursDesFiltres()
      .then((v) => actif && setValeurs(v))
      .catch((e) => actif && setMessage({ type: 'erreur', texte: e.message }))
    return () => {
      actif = false
    }
  }, [])

  // Listes en cascade : un site de la région choisie, une cellule du site (ou de la région) choisi
  const sites = valeurs.sites.filter((s) => !filtres.region || s.region === filtres.region)
  const codesSites = new Set(sites.map((s) => s.code))
  const cellules = valeurs.cellules.filter((c) => (filtres.site ? c.site === filtres.site : codesSites.has(c.site)))

  const changer = (champ) => (e) => {
    const valeur = e.target.value
    setMessage(null)
    setFiltres((f) => ({
      ...f,
      [champ]: valeur,
      // Changer la région ou le site vide les choix plus fins, qui pourraient ne plus correspondre
      ...(champ === 'region' ? { site: '', cellule: '' } : {}),
      ...(champ === 'site' ? { cellule: '' } : {}),
    }))
  }

  const periodeInvalide = filtres.date_debut && filtres.date_fin && filtres.date_debut > filtres.date_fin

  const exporter = async () => {
    setEnCours(true)
    setMessage(null)
    try {
      await exporterDonnees(filtres)
      setMessage({ type: 'succes', texte: 'Le fichier CSV a été téléchargé.' })
    } catch (e) {
      setMessage({ type: 'erreur', texte: e.message })
    } finally {
      setEnCours(false)
    }
  }

  return (
    <section className="card" aria-labelledby="titre-export" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
        <h2 id="titre-export" className="titre-carte">
          Exporter les données traitées
        </h2>
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>
          Le fichier ne contient que les mesures qui correspondent aux filtres. Sans filtre, toutes les mesures sont exportées
          (100 000 lignes au maximum).
        </span>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
        <label style={styleChamp}>
          Du
          <input type="date" value={filtres.date_debut} onChange={changer('date_debut')} />
        </label>
        <label style={styleChamp}>
          Au
          <input type="date" value={filtres.date_fin} onChange={changer('date_fin')} />
        </label>
        <label style={styleChamp}>
          Région
          <select value={filtres.region} onChange={changer('region')}>
            <option value="">Toutes les régions</option>
            {valeurs.regions.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </label>
        <label style={styleChamp}>
          Site
          <select value={filtres.site} onChange={changer('site')}>
            <option value="">Tous les sites</option>
            {sites.map((s) => (
              <option key={s.code} value={s.code}>
                {s.code}
              </option>
            ))}
          </select>
        </label>
        <label style={styleChamp}>
          Cellule
          <select value={filtres.cellule} onChange={changer('cellule')}>
            <option value="">Toutes les cellules</option>
            {cellules.map((c) => (
              <option key={c.code} value={c.code}>
                {c.code}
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

      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 12 }}>
        <button type="button" className="btn" onClick={exporter} disabled={enCours || Boolean(periodeInvalide)} style={{ opacity: enCours || periodeInvalide ? 0.6 : 1 }}>
          <IconeExport /> {enCours ? 'Export en cours…' : 'Exporter en CSV'}
        </button>
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>Séparateur point-virgule · UTF-8 · virgule décimale · s’ouvre dans Excel</span>
      </div>

      {message && (
        <p
          role={message.type === 'erreur' ? 'alert' : 'status'}
          style={{
            margin: 0,
            padding: '10px 14px',
            borderRadius: 12,
            fontWeight: 600,
            background: message.type === 'erreur' ? 'var(--rose-bg)' : 'var(--blue-bg)',
            color: message.type === 'erreur' ? 'var(--rose)' : 'var(--blue)',
          }}
        >
          {message.texte}
        </p>
      )}
    </section>
  )
}
