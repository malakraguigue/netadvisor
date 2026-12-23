import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listerAnomalies } from '../api/anomalies'
import { EnTetePage, Pastille } from '../components/commun'
import FiltresAnomalies from '../components/FiltresAnomalies'
import { AUCUN_FILTRE, INDICATEURS, TYPES_DETECTION } from '../libellesAnomalies'

// US-26 : anomalies actives, filtrées et par pages.
// US-25 : classées par gravité (critiques d'abord, puis moyennes, puis faibles), et de la mesure la
// plus récente à la plus ancienne. L'ordre, les compteurs et les pages viennent de l'API.

const boutonsGravite = [
  ['', 'Toutes', 'total'],
  ['CRITIQUE', 'Critiques', 'CRITIQUE'],
  ['MOYENNE', 'Moyennes', 'MOYENNE'],
  ['FAIBLE', 'Faibles', 'FAIBLE'],
]

// Libellé affiché par la pastille (couleurs dans data/demo.js : gravites)
const pastille = { CRITIQUE: 'Critique', MOYENNE: 'Moyenne', FAIBLE: 'Faible' }

const nombre = (valeur) => valeur.toLocaleString('fr-FR', { maximumFractionDigits: 2 })

const avecUnite = (valeur, indicateur) => `${nombre(valeur)} ${INDICATEURS[indicateur]?.[1] ?? ''}`.trim()

const libelle = (indicateur) => INDICATEURS[indicateur]?.[0] ?? indicateur

function reference(a) {
  if (a.valeur_reference === null) return '—'
  const valeur = avecUnite(a.valeur_reference, a.indicateur)
  if (a.type_detection === 'SEUIL') return a.operateur ? `Seuil ${a.operateur} ${valeur}` : `Seuil ${valeur}`
  return `Moyenne historique ${valeur}`
}

const jour = (date) => new Date(date).toLocaleDateString('fr-FR')

const styleCase = {
  padding: 12,
  borderRadius: 10,
  background: 'var(--subtle)',
  display: 'flex',
  flexDirection: 'column',
  gap: 4,
}

function Detail({ a }) {
  return (
    <aside className="card" aria-label="Détail de l’anomalie" style={{ flex: '1 1 300px', display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
        <span style={{ fontSize: 13, color: 'var(--muted)', fontWeight: 600 }}>
          A-{a.id_anomalie} · {TYPES_DETECTION[a.type_detection] ?? a.type_detection}
        </span>
        <Pastille sev={pastille[a.gravite]} />
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
        <h2 style={{ fontSize: 19, fontWeight: 600, color: 'var(--heading)' }}>{libelle(a.indicateur)}</h2>
        <span style={{ fontSize: 14, color: 'var(--label)' }}>
          {a.code_cellule} · {a.code_site} · {a.region}
        </span>
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>Mesure du {jour(a.date_mesure)}</span>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 10 }}>
        <div style={styleCase}>
          <span className="lbl">Mesuré</span>
          <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 20, fontWeight: 600 }}>
            {avecUnite(a.valeur_observee, a.indicateur)}
          </span>
        </div>
        <div style={styleCase}>
          <span className="lbl">Référence</span>
          <span style={{ fontSize: 14, fontWeight: 600, lineHeight: 1.4 }}>{reference(a)}</span>
        </div>
      </div>
      {a.cause_probable ? (
        <>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            <span className="lbl">Cause probable</span>
            <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55 }}>{a.cause_probable}</p>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6, padding: 14, borderRadius: 12, background: 'var(--violet-bg)' }}>
            <span className="lbl" style={{ color: 'var(--violet)' }}>
              Recommandation
            </span>
            <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55 }}>{a.action_recommandee}</p>
          </div>
          <Link to="/recommandations" className="btn">
            Suivre la recommandation
          </Link>
        </>
      ) : (
        <p style={{ margin: 0, fontSize: 14, color: 'var(--muted)' }}>Aucune recommandation générée pour cette anomalie.</p>
      )}
    </aside>
  )
}

function Pagination({ page, nbPages, total, onPage }) {
  if (nbPages <= 1) return null
  return (
    <nav aria-label="Pages des anomalies" style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 12, padding: '8px 8px 4px', flexWrap: 'wrap' }}>
      <span style={{ fontSize: 13, color: 'var(--muted)' }}>
        Page {page} sur {nbPages} · {total} anomalies
      </span>
      <button type="button" className="btn-petit" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        Précédente
      </button>
      <button type="button" className="btn-petit" disabled={page >= nbPages} onClick={() => onPage(page + 1)}>
        Suivante
      </button>
    </nav>
  )
}

export default function AnomaliesPage() {
  const [gravite, setGravite] = useState('')
  const [filtres, setFiltres] = useState(AUCUN_FILTRE)
  const [page, setPage] = useState(1)
  const [donnees, setDonnees] = useState(null) // { compteurs, anomalies, total, page, taille, nb_pages }
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')
  const [choisie, setChoisie] = useState(null)

  useEffect(() => {
    let actif = true
    listerAnomalies({ ...filtres, gravite, page })
      .then((reponse) => actif && setDonnees(reponse))
      .catch((e) => actif && setErreur(e.message))
      .finally(() => actif && setChargement(false))
    return () => {
      actif = false
    }
  }, [gravite, filtres, page])

  // Toute nouvelle recherche : chargement, retour à la première page sauf changement de page
  const recharger = () => {
    setChargement(true)
    setErreur('')
    setChoisie(null)
  }

  const filtrer = (cle) => {
    if (cle === gravite) return
    recharger()
    setGravite(cle)
    setPage(1)
  }

  const appliquerFiltres = (nouveaux) => {
    recharger()
    setFiltres({ ...nouveaux })
    setPage(1)
  }

  const changerPage = (numero) => {
    recharger()
    setPage(numero)
  }

  const lignes = donnees?.anomalies ?? []
  const sel = lignes.find((a) => a.id_anomalie === choisie) ?? lignes[0]
  const compteurs = donnees?.compteurs
  const filtresActifs = Object.values(filtres).some(Boolean)

  return (
    <>
      <EnTetePage
        titre="Anomalies"
        sousTitre="Anomalies actives, classées par gravité : critiques d’abord, puis moyennes et faibles, de la mesure la plus récente à la plus ancienne."
      />

      <FiltresAnomalies appliques={filtres} onAppliquer={appliquerFiltres} />

      <div role="group" aria-label="Filtrer par gravité" style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
        {boutonsGravite.map(([cle, nom, compteur]) => {
          const actif = cle === gravite
          return (
            <button
              key={cle || 'toutes'}
              type="button"
              aria-pressed={actif}
              onClick={() => filtrer(cle)}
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
              {compteurs ? `${nom} · ${compteurs[compteur]}` : nom}
            </button>
          )
        })}
      </div>

      {erreur && (
        <p role="alert" style={{ margin: 0, color: 'var(--rose)' }}>
          {erreur}
        </p>
      )}
      {chargement && <p style={{ margin: 0 }}>Chargement des anomalies…</p>}

      {!chargement && !erreur && lignes.length === 0 && (
        <p style={{ margin: 0, color: 'var(--muted)' }}>
          {gravite ? `Aucune anomalie active de gravité ${pastille[gravite].toLowerCase()}` : 'Aucune anomalie active'}
          {filtresActifs ? ' pour ces filtres.' : '.'}
        </p>
      )}

      {!chargement && !erreur && lignes.length > 0 && (
        <section style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'flex-start' }}>
          <div className="card" style={{ flex: '2 1 560px', minWidth: 0, padding: '8px 8px 4px' }}>
            <div style={{ overflowX: 'auto' }}>
              <table aria-label="Anomalies classées par gravité">
                <thead>
                  <tr>
                    <th>Gravité</th>
                    <th>Cellule</th>
                    <th>Indicateur</th>
                    <th>Valeur</th>
                    <th>Référence</th>
                    <th>Type</th>
                    <th>Mesure du</th>
                    <th>
                      <span className="cache">Action</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {lignes.map((a) => (
                    <tr
                      key={a.id_anomalie}
                      style={{ background: a.id_anomalie === sel.id_anomalie ? 'var(--sel)' : 'transparent', transition: 'background .2s' }}
                    >
                      <td>
                        <Pastille sev={pastille[a.gravite]} />
                      </td>
                      <td style={{ fontWeight: 600 }}>{a.code_cellule}</td>
                      <td>{libelle(a.indicateur)}</td>
                      <td style={{ fontWeight: 600 }}>{avecUnite(a.valeur_observee, a.indicateur)}</td>
                      <td style={{ color: 'var(--muted)' }}>{reference(a)}</td>
                      <td style={{ color: 'var(--muted)' }}>{TYPES_DETECTION[a.type_detection] ?? a.type_detection}</td>
                      <td style={{ color: 'var(--muted)' }}>{jour(a.date_mesure)}</td>
                      <td>
                        <button
                          type="button"
                          className="btn-petit"
                          onClick={() => setChoisie(a.id_anomalie)}
                          aria-label={`Voir le détail de A-${a.id_anomalie}`}
                        >
                          Détail
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={donnees.page} nbPages={donnees.nb_pages} total={donnees.total} onPage={changerPage} />
          </div>

          <Detail a={sel} />
        </section>
      )}
    </>
  )
}
