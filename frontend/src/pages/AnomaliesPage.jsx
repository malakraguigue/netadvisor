import { useState } from 'react'
import { Link } from 'react-router-dom'
import { EnTetePage, Pastille } from '../components/commun'
import { IconeExport } from '../components/icons'
import { anomalies } from '../data/demo'

const filtres = [
  ['all', 'Toutes · 22'],
  ['Critique', 'Critiques · 3'],
  ['Moyenne', 'Moyennes · 7'],
  ['Faible', 'Faibles · 12'],
]

const styleCase = {
  padding: 12,
  borderRadius: 10,
  background: 'var(--subtle)',
  display: 'flex',
  flexDirection: 'column',
  gap: 4,
}

export default function AnomaliesPage() {
  const [filtre, setFiltre] = useState('all')
  const [choisie, setChoisie] = useState('A-1042')

  const sel = anomalies.find((a) => a.id === choisie) ?? anomalies[0]
  const lignes = anomalies.filter((a) => filtre === 'all' || a.sev === filtre)

  return (
    <>
      <EnTetePage titre="Anomalies" sousTitre="Détectées par seuil configurable ou par écart à l’historique de la cellule.">
        <button type="button" className="btn2">
          <IconeExport /> Exporter
        </button>
      </EnTetePage>

      <div role="group" aria-label="Filtrer par gravité" style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
        {filtres.map(([cle, libelle]) => {
          const actif = cle === filtre
          return (
            <button
              key={cle}
              type="button"
              aria-pressed={actif}
              onClick={() => setFiltre(cle)}
              style={{
                minHeight: 44,
                padding: '0 16px',
                borderRadius: 999,
                fontFamily: 'inherit',
                fontSize: 14,
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all .2s',
                border: `1px solid ${actif ? '#2F6DB0' : 'var(--border2)'}`,
                background: actif ? '#2F6DB0' : 'var(--surface)',
                color: actif ? '#FFFFFF' : 'var(--text)',
              }}
            >
              {libelle}
            </button>
          )
        })}
      </div>

      <section style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'flex-start' }}>
        <div className="card" style={{ flex: '2 1 560px', minWidth: 0, padding: '8px 8px 4px' }}>
          <div style={{ overflowX: 'auto' }}>
            <table>
              <thead>
                <tr>
                  <th>Gravité</th>
                  <th>Cellule</th>
                  <th>Indicateur</th>
                  <th>Valeur</th>
                  <th>Référence</th>
                  <th>Type</th>
                  <th>Détectée</th>
                  <th>
                    <span className="cache">Action</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {lignes.map((a) => (
                  <tr key={a.id} style={{ background: a.id === sel.id ? 'var(--sel)' : 'transparent', transition: 'background .2s' }}>
                    <td>
                      <Pastille sev={a.sev} />
                    </td>
                    <td style={{ fontWeight: 600 }}>{a.cell}</td>
                    <td>{a.kpi}</td>
                    <td style={{ fontWeight: 600 }}>{a.val}</td>
                    <td style={{ color: 'var(--muted)' }}>{a.ref}</td>
                    <td style={{ color: 'var(--muted)' }}>{a.type}</td>
                    <td style={{ color: 'var(--muted)' }}>{a.date}</td>
                    <td>
                      <button type="button" className="btn-petit" onClick={() => setChoisie(a.id)} aria-label={`Voir le détail de ${a.id}`}>
                        Détail
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <aside className="card" aria-label="Détail de l’anomalie" style={{ flex: '1 1 300px', display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 13, color: 'var(--muted)', fontWeight: 600 }}>
              {sel.id} · {sel.type}
            </span>
            <Pastille sev={sel.sev} />
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            <h2 style={{ fontSize: 19, fontWeight: 600, color: 'var(--heading)' }}>{sel.kpi}</h2>
            <span style={{ fontSize: 14, color: 'var(--label)' }}>
              {sel.cell} · {sel.site}
            </span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 10 }}>
            <div style={styleCase}>
              <span className="lbl">Mesuré</span>
              <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 20, fontWeight: 600 }}>{sel.val}</span>
            </div>
            <div style={styleCase}>
              <span className="lbl">Référence</span>
              <span style={{ fontSize: 14, fontWeight: 600, lineHeight: 1.4 }}>{sel.ref}</span>
            </div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            <span className="lbl">Cause probable</span>
            <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55 }}>{sel.cause}</p>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6, padding: 14, borderRadius: 12, background: 'var(--violet-bg)' }}>
            <span className="lbl" style={{ color: 'var(--violet)' }}>
              Recommandation
            </span>
            <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55 }}>{sel.action}</p>
          </div>
          <Link to="/recommandations" className="btn">
            Suivre la recommandation
          </Link>
        </aside>
      </section>
    </>
  )
}
