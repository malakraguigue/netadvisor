import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { EnTetePage, Pastille } from '../components/commun'
import { IconeAttention, IconeExport, IconeFichier, IconeImport, IconeValide } from '../components/icons'
import { colonnesCsv, historiqueImports } from '../data/demo'

const etapesEtl = [
  ['E', 'Extract', 'Lecture du fichier', 0, 33],
  ['T', 'Transform', 'Nettoyage et normalisation', 33, 66],
  ['L', 'Load', 'Chargement en transaction', 66, 100],
]

const verifications = [
  [true, '9 colonnes attendues présentes'],
  [true, 'Séparateur détecté : point-virgule'],
  [true, 'Taille 6,2 Mo, sous la limite de 50 Mo'],
  [false, '2 formats de date, uniformisés par l’ETL'],
]

const bilan = [
  ['Lignes chargées', '47 905', 'var(--blue-bg)', 'var(--blue)'],
  ['Valeurs manquantes traitées', '1 120', 'var(--violet-bg)', 'var(--violet)'],
  ['Doublons supprimés', '214', 'var(--subtle)', 'var(--text)'],
  ['Lignes rejetées', '193', 'var(--rose-bg)', 'var(--rose)'],
]

export default function ImportPage() {
  // TEMPORAIRE : simulation du prototype. US-06 branchera l'envoi réel (POST /imports).
  const [lance, setLance] = useState(false)
  const [pct, setPct] = useState(0)
  const enCours = lance && pct < 100
  const fini = lance && pct >= 100

  useEffect(() => {
    if (!enCours) return undefined
    const minuteur = setInterval(() => setPct((v) => Math.min(100, v + 5)), 140)
    return () => clearInterval(minuteur)
  }, [enCours])

  const lancer = () => {
    setPct(0)
    setLance(true)
  }

  const statut = !lance ? 'Prêt à lancer' : enCours ? `Traitement en cours… ${pct} %` : 'Terminé en 38 s'
  const libelleBouton = enCours ? 'Traitement…' : fini ? 'Relancer le traitement' : 'Lancer le traitement'

  const etapes = etapesEtl.map(([marque, nom, desc, debut, fin]) => {
    const terminee = pct >= fin
    const active = enCours && pct >= debut && pct < fin
    return { marque: terminee ? '✓' : marque, nom, desc, terminee, active }
  })

  return (
    <>
      <EnTetePage
        titre="Import des données"
        sousTitre="Importez un fichier CSV de KPI réseau. L’ETL le nettoie et le charge dans la base Oracle."
      />

      <section style={{ display: 'flex', flexWrap: 'wrap', gap: 16 }}>
        <div className="card" style={{ flex: '2 1 480px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 18 }}>
          <h2 className="titre-carte">1. Choisir le fichier</h2>
          <div
            style={{
              border: '2px dashed var(--dropline)',
              borderRadius: 14,
              background: 'var(--drop)',
              padding: '28px 24px',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 10,
              textAlign: 'center',
            }}
          >
            <IconeImport taille={44} epaisseur={1.6} couleur="var(--c1)" />
            <span style={{ fontSize: 16, fontWeight: 600 }}>Glissez votre fichier CSV ici</span>
            <span style={{ fontSize: 13, color: 'var(--muted)' }}>Séparateur ; ou , · 50 Mo maximum</span>
            <button type="button" className="btn2">
              Parcourir les fichiers
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--label)' }}>Colonnes attendues</span>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {colonnesCsv.map((c) => (
                <span
                  key={c}
                  style={{
                    fontFamily: 'ui-monospace, Menlo, monospace',
                    fontSize: 12,
                    padding: '4px 8px',
                    borderRadius: 6,
                    background: 'var(--blue-bg)',
                    color: 'var(--blue)',
                  }}
                >
                  {c}
                </span>
              ))}
            </div>
          </div>

          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              alignItems: 'center',
              gap: 12,
              padding: 14,
              borderRadius: 12,
              background: 'var(--subtle)',
              border: '1px solid var(--border)',
            }}
          >
            <IconeFichier couleur="var(--blue)" />
            <div style={{ display: 'flex', flexDirection: 'column', gap: 2, flex: '1 1 200px' }}>
              <span style={{ fontWeight: 600, fontSize: 14 }}>kpi_reseau_2026-12-05.csv</span>
              <span style={{ fontSize: 13, color: 'var(--muted)' }}>6,2 Mo · 48 312 lignes</span>
            </div>
            <button type="button" className="btn" onClick={lancer} disabled={enCours} style={{ opacity: enCours ? 0.6 : 1 }}>
              {libelleBouton}
            </button>
          </div>
        </div>

        <div className="card" style={{ flex: '1 1 280px', display: 'flex', flexDirection: 'column', gap: 6 }}>
          <h2 className="titre-carte" style={{ marginBottom: 6 }}>
            2. Vérification du format
          </h2>
          {verifications.map(([ok, texte]) => (
            <div
              key={texte}
              style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 14, padding: '10px 0', borderBottom: '1px solid var(--grid)' }}
            >
              {ok ? <IconeValide /> : <IconeAttention />}
              {texte}
            </div>
          ))}
          <p style={{ margin: '8px 0 0', fontSize: 13, color: 'var(--muted)', lineHeight: 1.5 }}>
            Un fichier qui échoue à ces contrôles est refusé avant l’ETL : la base n’est pas touchée.
          </p>
        </div>
      </section>

      <section className="card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'baseline', gap: 8 }}>
          <h2 className="titre-carte">3. Traitement ETL et rapport de qualité</h2>
          <span style={{ fontSize: 13, color: 'var(--muted)' }}>{statut}</span>
        </div>
        <div
          role="progressbar"
          aria-label="Progression du traitement"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={pct}
          style={{ height: 10, borderRadius: 999, background: 'var(--grid)', overflow: 'hidden' }}
        >
          <div style={{ height: '100%', borderRadius: 999, background: '#2F6DB0', transition: 'width .25s linear', width: `${pct}%` }} />
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 10 }}>
          {etapes.map((e) => (
            <div
              key={e.nom}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '12px 14px',
                borderRadius: 12,
                border: '1px solid var(--border)',
                background: e.active ? 'var(--blue-bg)' : 'var(--surface)',
              }}
            >
              <span
                style={{
                  width: 26,
                  height: 26,
                  borderRadius: '50%',
                  display: 'inline-flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: 13,
                  fontWeight: 700,
                  background: e.terminee ? '#2F6DB0' : e.active ? '#3C7DC4' : 'var(--grid)',
                  color: e.terminee || e.active ? '#FFFFFF' : 'var(--muted)',
                }}
              >
                {e.marque}
              </span>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <span style={{ fontWeight: 600, fontSize: 14 }}>{e.nom}</span>
                <span style={{ fontSize: 12, color: 'var(--muted)' }}>{e.desc}</span>
              </div>
            </div>
          ))}
        </div>

        {fini && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: 12 }}>
              {bilan.map(([libelle, valeur, fond, texte]) => (
                <div
                  key={libelle}
                  className="fade"
                  style={{ padding: 16, borderRadius: 12, background: fond, display: 'flex', flexDirection: 'column', gap: 4 }}
                >
                  <span style={{ fontSize: 13, color: texte, fontWeight: 600 }}>{libelle}</span>
                  <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 26, fontWeight: 600, color: texte }}>{valeur}</span>
                </div>
              ))}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
              <Link to="/tableau-de-bord" className="btn">
                Voir le tableau de bord
              </Link>
              <Link to="/anomalies" className="btn2">
                3 nouvelles anomalies détectées
              </Link>
              <button type="button" className="btn2">
                <IconeExport /> Lignes rejetées (CSV)
              </button>
            </div>
          </div>
        )}
      </section>

      <section className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
          <h2 className="titre-carte">Historique des imports</h2>
          <Link to="/imports" className="btn2">
            Historique réel et rapports de qualité
          </Link>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Fichier</th>
                <th>Auteur</th>
                <th>Lignes chargées</th>
                <th>Statut</th>
                <th>Rapport</th>
              </tr>
            </thead>
            <tbody>
              {[
                ...(fini
                  ? [{ date: '05/12/2026 08:00', fichier: 'kpi_reseau_2026-12-05.csv', lignes: '47 905', statut: 'Réussi', sev: 'Faible', nouveau: true }]
                  : []),
                ...historiqueImports,
              ].map((h) => (
                <tr key={h.date} className={h.nouveau ? 'fade' : undefined}>
                  <td>{h.date}</td>
                  <td>{h.fichier}</td>
                  <td>Analyste réseau</td>
                  <td>{h.lignes}</td>
                  <td>
                    <Pastille sev={h.sev}>{h.statut}</Pastille>
                  </td>
                  <td>
                    <a href="#" style={{ fontWeight: 600 }}>
                      Voir
                    </a>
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
