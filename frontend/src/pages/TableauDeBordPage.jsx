import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { lireEvolution, lireResume } from '../api/kpi'
import { EnTetePage, Pastille } from '../components/commun'
import FiltresTableauDeBord from '../components/FiltresTableauDeBord'
import GraphiquesEvolution from '../components/GraphiquesEvolution'
import { IconeImport } from '../components/icons'
import { cellulesFaibles } from '../data/demo'
import { peut } from '../droits'
import { KPI_TABLEAU_DE_BORD, nombre } from '../libellesKpi'
import { lireSession } from '../session'

// US-17 : KPI principaux avec leur unité, selon la période et les filtres.
// US-18 : filtres période, région, site et cellule (components/FiltresTableauDeBord.jsx).
// US-19 : un graphique d'évolution par KPI (components/GraphiquesEvolution.jsx).
// Les valeurs sont calculées par l'API (/kpi/resume, /kpi/evolution) : aucun calcul ici.
// L'encart des anomalies et le classement des cellules sont encore des données de démonstration.

const resumeAnomalies = [
  ['Critiques', 3, 'var(--rose-bg)', 'var(--rose)'],
  ['Moyennes', 7, 'var(--violet-bg)', 'var(--violet)'],
  ['Faibles', 12, 'var(--blue-bg)', 'var(--blue)'],
]

const SANS_LIEU = { region: '', site: '', cellule: '' }

// RG-DSH-01 : par défaut, la semaine qui se termine à la date de la dernière mesure chargée
// (et non à la date du jour). derniereMesure : « 2026-11-30T00:00:00 ».
function periodeParDefaut(derniereMesure) {
  const fin = derniereMesure.slice(0, 10)
  const debut = new Date(`${fin}T00:00:00Z`)
  debut.setUTCDate(debut.getUTCDate() - 6)
  return { debut: debut.toISOString().slice(0, 10), fin, ...SANS_LIEU }
}

// « 2026-11-30 » ou « 2026-11-30T08:00:00 » -> « 30/11/2026 »
const jour = (valeur) => new Date(`${valeur.slice(0, 10)}T00:00:00`).toLocaleDateString('fr-FR')

function sousTitre(filtres, resume) {
  if (!resume) return 'Indicateurs clés du réseau'
  const debut = filtres.debut || resume.premiere_mesure
  const fin = filtres.fin || resume.derniere_mesure
  const periode = debut && fin ? `Du ${jour(debut)} au ${jour(fin)}` : 'Toute la période'
  const mesures = `${resume.nb_mesures.toLocaleString('fr-FR')} mesure${resume.nb_mesures > 1 ? 's' : ''}`
  return `${periode} · ${mesures}`
}

function CartesKpi({ resume }) {
  return (
    <section aria-label="Indicateurs clés" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: 16 }}>
      {KPI_TABLEAU_DE_BORD.map(({ cle, libelle, calcul }) => {
        const valeur = resume[cle]
        const unite = resume.unites?.[cle] ?? ''
        return (
          <div key={cle} className="card" role="group" aria-label={libelle} style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <span style={{ fontSize: 13, color: 'var(--muted)', fontWeight: 500 }}>{libelle}</span>
            <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 28, fontWeight: 600, color: 'var(--text)' }}>
              {valeur === null || valeur === undefined ? '—' : `${nombre(valeur)} ${unite}`}
            </span>
            <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--blue)' }}>{calcul}</span>
          </div>
        )
      })}
    </section>
  )
}

function BaseVide({ peutImporter }) {
  return (
    <section className="card" role="status" style={{ display: 'flex', flexDirection: 'column', gap: 12, alignItems: 'flex-start' }}>
      <h2 className="titre-carte">Aucune donnée chargée</h2>
      {peutImporter ? (
        <>
          <p style={{ margin: 0 }}>Importez un premier fichier CSV de mesures pour remplir le tableau de bord.</p>
          <Link to="/import" className="btn">
            <IconeImport /> Importer un fichier
          </Link>
        </>
      ) : (
        <p style={{ margin: 0 }}>
          Le tableau de bord se remplira dès qu’un analyste ou l’administrateur aura importé un premier fichier de mesures.
        </p>
      )}
    </section>
  )
}

export default function TableauDeBordPage() {
  const peutImporter = peut(lireSession()?.utilisateur?.role, 'imports')
  const [parDefaut, setParDefaut] = useState(null) // filtres remis par « Réinitialiser »
  const [filtres, setFiltres] = useState(null) // filtres appliqués
  const [donnees, setDonnees] = useState(null) // { resume, evolution }
  const [baseVide, setBaseVide] = useState(false)
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')

  // Premier appel sans filtre : base vide, ou date de la dernière mesure pour la période par défaut
  useEffect(() => {
    let actif = true
    lireResume({})
      .then((resume) => {
        if (!actif) return
        if (resume.base_vide || !resume.derniere_mesure) {
          setBaseVide(true)
          setChargement(false)
          return
        }
        const defaut = periodeParDefaut(resume.derniere_mesure)
        setParDefaut(defaut)
        setFiltres(defaut)
      })
      .catch((e) => {
        if (!actif) return
        setErreur(e.message)
        setChargement(false)
      })
    return () => {
      actif = false
    }
  }, [])

  // Toute application des filtres met à jour les cartes et les graphiques (US-18)
  useEffect(() => {
    if (!filtres) return undefined
    let actif = true
    Promise.all([lireResume(filtres), lireEvolution(filtres)])
      .then(([resume, evolution]) => actif && setDonnees({ resume, evolution }))
      .catch((e) => actif && setErreur(e.message))
      .finally(() => actif && setChargement(false))
    return () => {
      actif = false
    }
  }, [filtres])

  const appliquer = (nouveaux) => {
    setChargement(true)
    setErreur('')
    setFiltres({ ...nouveaux })
  }

  return (
    <>
      <EnTetePage titre="Tableau de bord" sousTitre={sousTitre(filtres ?? {}, donnees?.resume)}>
        {peutImporter && (
          <Link to="/import" className="btn">
            <IconeImport /> Importer
          </Link>
        )}
      </EnTetePage>

      {parDefaut && <FiltresTableauDeBord appliques={filtres} parDefaut={parDefaut} onAppliquer={appliquer} />}

      {erreur && (
        <p role="alert" className="card" style={{ margin: 0, color: 'var(--rose)', fontWeight: 600 }}>
          {erreur}
        </p>
      )}

      {baseVide && <BaseVide peutImporter={peutImporter} />}

      {chargement && !erreur && (
        <p role="status" style={{ margin: 0, color: 'var(--muted)' }}>
          Chargement des indicateurs…
        </p>
      )}

      {donnees && !chargement && !erreur && (
        <>
          <CartesKpi resume={donnees.resume} />
          <GraphiquesEvolution evolution={donnees.evolution} />
        </>
      )}

      <section style={{ display: 'flex', flexWrap: 'wrap', gap: 16 }}>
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
