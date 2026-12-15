import { useState } from 'react'
import { EnTetePage, Pastille } from '../components/commun'
import { IconeExport } from '../components/icons'
import { anomalies, statutsInitiaux } from '../data/demo'

const options = [
  ['todo', 'À traiter', '#C4898E', '#14213D'],
  ['doing', 'En cours', '#8B6A9F', '#FFFFFF'],
  ['done', 'Traitée', '#2F6DB0', '#FFFFFF'],
]
const notes = {
  todo: 'Aucune action engagée',
  doing: 'Action engagée, à vérifier sur le terrain',
  done: 'Clôturée, gardée dans l’historique',
}
const compteurs = [
  ['todo', 'À traiter', 'var(--rose-bg)', 'var(--rose)'],
  ['doing', 'En cours', 'var(--violet-bg)', 'var(--violet)'],
  ['done', 'Traitées', 'var(--blue-bg)', 'var(--blue)'],
]

export default function RecommandationsPage() {
  const [statuts, setStatuts] = useState(statutsInitiaux)
  const compter = (k) => Object.values(statuts).filter((s) => s === k).length

  return (
    <>
      <EnTetePage
        titre="Recommandations"
        sousTitre="Une cause probable et une action pour chaque anomalie. La décision finale reste au responsable."
      >
        <button type="button" className="btn2">
          <IconeExport /> Exporter
        </button>
      </EnTetePage>

      <section aria-label="Suivi des actions" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16 }}>
        {compteurs.map(([cle, libelle, fond, texte]) => (
          <div
            key={cle}
            className="card"
            style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: fond, borderColor: 'transparent' }}
          >
            <span style={{ fontWeight: 600, color: texte }}>{libelle}</span>
            <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 28, fontWeight: 600, color: texte }}>{compter(cle)}</span>
          </div>
        ))}
      </section>

      <section style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {anomalies.map((r) => (
          <article key={r.id} className="card" style={{ display: 'flex', flexWrap: 'wrap', gap: 20, alignItems: 'flex-start' }}>
            <div style={{ flex: '1 1 200px', display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
                <Pastille sev={r.sev} />
                <span style={{ fontSize: 13, color: 'var(--muted)' }}>{r.id}</span>
              </div>
              <h2 style={{ fontSize: 17, fontWeight: 600, color: 'var(--heading)' }}>
                {r.kpi} {r.val}
              </h2>
              <span style={{ fontSize: 14, color: 'var(--label)' }}>
                {r.cell} · {r.site}
              </span>
            </div>
            <div style={{ flex: '2 1 320px', display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                <span className="lbl">Cause probable</span>
                <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55 }}>{r.cause}</p>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                <span className="lbl">Action recommandée</span>
                <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55, fontWeight: 500 }}>{r.action}</p>
              </div>
            </div>
            <div style={{ flex: '1 1 280px', display: 'flex', flexDirection: 'column', gap: 8 }}>
              <span className="lbl">Statut</span>
              <div
                role="group"
                aria-label={`Statut de ${r.id}`}
                style={{
                  display: 'flex',
                  gap: 4,
                  flexWrap: 'wrap',
                  padding: 4,
                  borderRadius: 10,
                  background: 'var(--subtle)',
                  border: '1px solid var(--border)',
                }}
              >
                {options.map(([cle, libelle, fond, texte]) => {
                  const actif = statuts[r.id] === cle
                  return (
                    <button
                      key={cle}
                      type="button"
                      aria-pressed={actif}
                      onClick={() => setStatuts((s) => ({ ...s, [r.id]: cle }))}
                      style={{
                        flex: '1 1 auto',
                        minHeight: 40,
                        padding: '0 12px',
                        borderRadius: 8,
                        fontFamily: 'inherit',
                        fontSize: 13,
                        fontWeight: 600,
                        cursor: 'pointer',
                        transition: 'all .2s',
                        border: 0,
                        background: actif ? fond : 'transparent',
                        color: actif ? texte : 'var(--label)',
                      }}
                    >
                      {libelle}
                    </button>
                  )
                })}
              </div>
              <span style={{ fontSize: 12, color: 'var(--muted)' }}>{notes[statuts[r.id]]}</span>
            </div>
          </article>
        ))}
      </section>
    </>
  )
}
