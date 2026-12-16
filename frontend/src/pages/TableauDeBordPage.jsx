import { useState } from 'react'
import { Link } from 'react-router-dom'
import { EnTetePage, Pastille } from '../components/commun'
import { IconeExport, IconeImport } from '../components/icons'
import { cellulesFaibles, libellesKpi, periodes } from '../data/demo'

const XS = [48, 143, 237, 332, 427, 521, 616]
const y = (v) => Math.round((210 - (v - 1) * 95) * 10) / 10
const points = (serie) => serie.map((v, i) => `${XS[i]},${y(v)}`).join(' ')

const resumeAnomalies = [
  ['Critiques', 3, 'var(--rose-bg)', 'var(--rose)'],
  ['Moyennes', 7, 'var(--violet-bg)', 'var(--violet)'],
  ['Faibles', 12, 'var(--blue-bg)', 'var(--blue)'],
]

function Legende({ trait, children }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
      <span style={{ width: 14, display: 'inline-block', ...trait }} />
      {children}
    </span>
  )
}

export default function TableauDeBordPage() {
  const [periode, setPeriode] = useState('7j')
  const p = periodes[periode]

  return (
    <>
      <EnTetePage titre="Tableau de bord" sousTitre="Données de test · dernier import le 05/12/2026 à 08:00">
        <div
          role="group"
          aria-label="Période"
          style={{ display: 'flex', gap: 4, padding: 4, borderRadius: 12, background: 'var(--surface)', border: '1px solid var(--border)' }}
        >
          {Object.entries(periodes).map(([cle, def]) => {
            const actif = cle === periode
            return (
              <button
                key={cle}
                type="button"
                aria-pressed={actif}
                onClick={() => setPeriode(cle)}
                style={{
                  minHeight: 36,
                  padding: '0 14px',
                  border: 0,
                  borderRadius: 8,
                  fontFamily: 'inherit',
                  fontSize: 13,
                  fontWeight: 600,
                  cursor: 'pointer',
                  background: actif ? '#2F6DB0' : 'transparent',
                  color: actif ? '#FFFFFF' : 'var(--label)',
                }}
              >
                {def.bouton}
              </button>
            )
          })}
        </div>
        <button type="button" className="btn2">
          <IconeExport /> Exporter
        </button>
        <Link to="/import" className="btn">
          <IconeImport /> Importer
        </Link>
      </EnTetePage>

      <section
        className="card"
        aria-label="Filtres"
        style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: 16, alignItems: 'end', padding: '16px 20px' }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label htmlFor="f-region">Région</label>
          <select id="f-region">
            <option>Toutes les régions</option>
            <option>Tanger-Tétouan-Al Hoceïma</option>
            <option>Casablanca-Settat</option>
            <option>Rabat-Salé-Kénitra</option>
          </select>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label htmlFor="f-site">Site</label>
          <select id="f-site">
            <option>Tous les sites</option>
            <option>Tanger Médina</option>
            <option>Tétouan Centre</option>
          </select>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label htmlFor="f-cellule">Cellule</label>
          <select id="f-cellule">
            <option>Toutes les cellules</option>
            <option>TNG-0412-A</option>
          </select>
        </div>
        <button type="button" className="btn" style={{ background: 'var(--side)' }}>
          Appliquer les filtres
        </button>
      </section>

      <section aria-label="Indicateurs clés" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: 16 }}>
        {libellesKpi.map((libelle, i) => {
          const mauvais = i === 1 && p.alerte
          return (
            <div
              key={libelle}
              className="card"
              style={{
                display: 'flex',
                flexDirection: 'column',
                gap: 8,
                borderColor: mauvais ? '#C4898E' : 'var(--border)',
                background: mauvais ? 'var(--rose-bg)' : 'var(--surface)',
              }}
            >
              <span style={{ fontSize: 13, color: 'var(--muted)', fontWeight: 500 }}>{libelle}</span>
              <span
                style={{ fontFamily: 'Poppins, sans-serif', fontSize: 28, fontWeight: 600, color: mauvais ? 'var(--rose)' : 'var(--text)' }}
              >
                {p.k[i]}
              </span>
              <span
                style={{
                  fontSize: 13,
                  fontWeight: 600,
                  color: mauvais ? 'var(--rose)' : i === 1 ? 'var(--violet)' : 'var(--blue)',
                }}
              >
                {p.d[i]}
              </span>
            </div>
          )
        })}
      </section>

      <section style={{ display: 'flex', flexWrap: 'wrap', gap: 16 }}>
        <div className="card" style={{ flex: '2 1 520px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 8, alignItems: 'baseline' }}>
            <h2 className="titre-carte">Taux de coupure d&apos;appels · {p.label}</h2>
            <div style={{ display: 'flex', gap: 16, fontSize: 13, color: 'var(--muted)' }}>
              <Legende trait={{ height: 3, background: 'var(--c1)' }}>Réseau</Legende>
              <Legende trait={{ height: 3, background: 'var(--c2)' }}>Région Tanger</Legende>
              <Legende trait={{ height: 0, borderTop: '2px dashed var(--c3)' }}>Seuil 2 %</Legende>
            </div>
          </div>
          <svg
            viewBox="0 0 640 240"
            role="img"
            aria-label={`Taux de coupure sur ${p.label} : ${p.k[1]} pour le réseau`}
            style={{ width: '100%', height: 'auto' }}
          >
            <g style={{ stroke: 'var(--grid)' }} strokeWidth="1">
              {[20, 67.5, 162.5, 210].map((ly) => (
                <line key={ly} x1="40" y1={ly} x2="630" y2={ly} />
              ))}
            </g>
            <g fontSize="11" fontFamily="Inter, sans-serif" style={{ fill: 'var(--muted)' }}>
              {[
                ['3 %', 24],
                ['2,5 %', 71],
                ['2 %', 119],
                ['1,5 %', 166],
                ['1 %', 214],
              ].map(([t, ty]) => (
                <text key={t} x="0" y={ty}>
                  {t}
                </text>
              ))}
              {p.xl.map((t, i) => (
                <text key={i} x={XS[i]} y="232" textAnchor="middle">
                  {t}
                </text>
              ))}
            </g>
            <line x1="40" y1="115" x2="630" y2="115" style={{ stroke: 'var(--c3)' }} strokeWidth="1.5" strokeDasharray="6 5" />
            <polyline points={points(p.net)} fill="none" style={{ stroke: 'var(--c1)' }} strokeWidth="3" strokeLinejoin="round" />
            <polyline points={points(p.reg)} fill="none" style={{ stroke: 'var(--c2)' }} strokeWidth="3" strokeLinejoin="round" />
            <circle cx="616" cy={y(p.net[6])} r="5" style={{ fill: 'var(--c1)' }} />
            <circle cx="616" cy={y(p.reg[6])} r="5" style={{ fill: 'var(--c2)' }} />
          </svg>
        </div>

        <div className="card" style={{ flex: '1 1 260px', display: 'flex', flexDirection: 'column', gap: 12 }}>
          <h2 className="titre-carte">Anomalies actives</h2>
          {resumeAnomalies.map(([libelle, nombre, fond, texte]) => (
            <Link
              key={libelle}
              to="/anomalies"
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                padding: 14,
                borderRadius: 12,
                background: fond,
                color: texte,
                textDecoration: 'none',
              }}
            >
              <span style={{ fontWeight: 600 }}>{libelle}</span>
              <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 24, fontWeight: 600 }}>{nombre}</span>
            </Link>
          ))}
          <Link to="/recommandations" className="btn2" style={{ marginTop: 'auto' }}>
            4 recommandations à traiter
          </Link>
        </div>
      </section>

      <section className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 8, alignItems: 'baseline' }}>
          <h2 className="titre-carte">Cellules les moins performantes</h2>
          <span style={{ fontSize: 13, color: 'var(--muted)' }}>Classées par taux de coupure</span>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Cellule</th>
                <th>Site</th>
                <th>Région</th>
                <th>Taux de coupure</th>
                <th>Débit moyen</th>
                <th>Disponibilité</th>
                <th>Anomalies</th>
                <th>
                  <span className="cache">Lien</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {cellulesFaibles.map((c, i) => (
                <tr key={c.cell}>
                  <td style={{ color: 'var(--muted)', fontWeight: 600 }}>{i + 1}</td>
                  <td style={{ fontWeight: 600 }}>{c.cell}</td>
                  <td>{c.site}</td>
                  <td>{c.region}</td>
                  <td style={{ fontWeight: 600, color: c.alerte ? 'var(--rose)' : 'var(--text)' }}>{c.coupure}</td>
                  <td>{c.debit}</td>
                  <td>{c.dispo}</td>
                  <td>
                    <Pastille sev={c.sev}>{c.anomalies}</Pastille>
                  </td>
                  <td>
                    <Link to="/anomalies" style={{ fontWeight: 600, fontSize: 13 }}>
                      Voir
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
