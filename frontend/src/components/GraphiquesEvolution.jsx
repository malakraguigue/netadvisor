// Évolution des KPI dans le temps (US-19) : un graphique par KPI, avec l'axe du temps, l'unité et
// une légende. Au survol d'un point, la date et la valeur exacte s'affichent. Les graphiques se
// placent sur une ou deux colonnes selon la largeur de l'écran (lisibles sur tablette).
// La granularité (heure ou jour) est choisie par l'API selon la période filtrée.
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { KPI_TABLEAU_DE_BORD, nombre } from '../libellesKpi'

const date = (instant) => new Date(instant)

// Étiquette de l'axe du temps : « 25/11 » par jour, « 25/11 14h » par heure
function etiquetteAxe(instant, granularite) {
  const d = date(instant)
  const jour = d.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' })
  return granularite === 'heure' ? `${jour} ${String(d.getHours()).padStart(2, '0')}h` : jour
}

// Date complète de la bulle de survol
function etiquetteBulle(instant, granularite) {
  const d = date(instant)
  const jour = d.toLocaleDateString('fr-FR')
  return granularite === 'heure' ? `${jour} à ${String(d.getHours()).padStart(2, '0')}h` : jour
}

function Graphique({ cle, libelle, unite, couleur, points, granularite }) {
  const valeurs = points.filter((p) => p[cle] !== null)
  return (
    <figure className="card" style={{ margin: 0, display: 'flex', flexDirection: 'column', gap: 8, minWidth: 0 }}>
      <figcaption>
        <h3 className="titre-carte" style={{ margin: 0 }}>
          {libelle} ({unite})
        </h3>
      </figcaption>
      {valeurs.length === 0 ? (
        <p style={{ margin: 0, fontSize: 14, color: 'var(--muted)' }}>Aucune valeur sur la période.</p>
      ) : (
        <div role="img" aria-label={`${libelle} en ${unite}, ${valeurs.length} points`} style={{ width: '100%', height: 240 }}>
          <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 320, height: 240 }}>
            <LineChart data={points} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
              <CartesianGrid stroke="var(--grid)" vertical={false} />
              <XAxis
                dataKey="instant"
                tickFormatter={(instant) => etiquetteAxe(instant, granularite)}
                tick={{ fontSize: 11, fill: 'var(--muted)' }}
                minTickGap={16}
              />
              <YAxis
                width={56}
                tick={{ fontSize: 11, fill: 'var(--muted)' }}
                tickFormatter={(v) => nombre(v)}
                domain={['auto', 'auto']}
              />
              <Tooltip
                labelFormatter={(instant) => etiquetteBulle(instant, granularite)}
                formatter={(valeur) => [`${nombre(valeur)} ${unite}`, libelle]}
                contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 8, color: 'var(--text)' }}
              />
              <Legend wrapperStyle={{ fontSize: 13 }} />
              <Line
                type="monotone"
                dataKey={cle}
                name={`${libelle} (${unite})`}
                stroke={couleur}
                strokeWidth={2.5}
                dot={{ r: 3 }}
                activeDot={{ r: 5 }}
                connectNulls
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </figure>
  )
}

// evolution : réponse de GET /kpi/evolution
export default function GraphiquesEvolution({ evolution }) {
  const { granularite, unites, points } = evolution
  return (
    <section aria-label="Évolution des KPI" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 8, alignItems: 'baseline' }}>
        <h2 className="titre-carte">Évolution des KPI</h2>
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>
          {granularite === 'heure' ? 'Un point par heure' : 'Un point par jour'}
        </span>
      </div>
      {points.length === 0 ? (
        <p className="card" style={{ margin: 0, color: 'var(--muted)' }}>
          Aucune mesure pour ces filtres.
        </p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 380px), 1fr))', gap: 16 }}>
          {KPI_TABLEAU_DE_BORD.map(({ cle, libelle, couleur }) => (
            <Graphique
              key={cle}
              cle={cle}
              libelle={libelle}
              unite={unites[cle] ?? ''}
              couleur={couleur}
              points={points}
              granularite={granularite}
            />
          ))}
        </div>
      )}
    </section>
  )
}
