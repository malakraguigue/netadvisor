import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { envoyerFichier, lireProgression } from '../api/envoiImport.js'
import { lireRapport } from '../api/imports.js'
import { EnTetePage, Pastille } from '../components/commun'
import ExportDonnees from '../components/ExportDonnees'
import { IconeAttention, IconeFichier, IconeImport, IconeValide } from '../components/icons'
import { peut } from '../droits'
import { lireSession } from '../session'
import { COLONNES_OFFICIELLES, FORMAT_ATTENDU, TAILLE_MAX_MO, formaterTaille, verifierFichier } from '../utils/fichierCsv'

const INTERVALLE_SUIVI_MS = 1000

// Étapes de l'ETL, dans l'ordre où l'API les signale (GET /imports/{id}/progression).
// Tant que l'API n'a pas encore signalé d'étape, les trois sont affichées « en cours ».
const etapesEtl = [
  { cle: 'lecture', marque: 'E', nom: 'Extract', desc: 'Lecture du fichier' },
  { cle: 'nettoyage', marque: 'T', nom: 'Transform', desc: 'Nettoyage et contrôle des valeurs' },
  { cle: 'chargement', marque: 'L', nom: 'Load', desc: 'Chargement en transaction' },
]
const avancement = { envoi: 5, lecture: 20, nettoyage: 50, chargement: 80 }

const resultats = {
  REUSSI: { sev: 'Faible', titre: 'Import réussi' },
  PARTIEL: { sev: 'Moyenne', titre: 'Import partiel : des lignes ont été rejetées' },
  REFUSE: { sev: 'Critique', titre: 'Fichier refusé : rien n’a été chargé' },
  ECHEC: { sev: 'Critique', titre: 'Échec du chargement : la base n’a pas été modifiée' },
}

const nombre = (n) => (n ?? 0).toLocaleString('fr-FR')

function bilanDuRapport(r) {
  return [
    ['Lignes lues', r.nb_lignes_lues, 'var(--subtle)', 'var(--text)'],
    ['Lignes chargées', r.nb_lignes_chargees, 'var(--blue-bg)', 'var(--blue)'],
    ['Valeurs manquantes traitées', r.nb_valeurs_manquantes, 'var(--violet-bg)', 'var(--violet)'],
    ['Doublons supprimés', r.nb_doublons, 'var(--subtle)', 'var(--text)'],
    ['Lignes rejetées', r.nb_lignes_rejetees, 'var(--rose-bg)', 'var(--rose)'],
  ]
}

// État d'une étape : terminée, en cours, en erreur ou à venir
function etatEtape(index, phase, etape, statut) {
  if (phase === 'fini') {
    if (statut === 'REFUSE') return index === 0 ? 'erreur' : 'attente'
    if (statut === 'ECHEC') return index === 2 ? 'erreur' : 'terminee'
    return 'terminee'
  }
  if (phase !== 'traitement') return 'attente'
  if (!etape || etape === 'envoi') return 'active'
  const courante = etapesEtl.findIndex((e) => e.cle === etape)
  if (index < courante) return 'terminee'
  return index === courante ? 'active' : 'attente'
}

function AccesReserve() {
  return (
    <section className="card" style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
      <IconeAttention />
      <p style={{ margin: 0 }}>
        L’import de fichiers est réservé à l’analyste et à l’administrateur. Vous pouvez consulter{' '}
        <Link to="/imports">l’historique des imports et leurs rapports de qualité</Link>.
      </p>
    </section>
  )
}

export default function ImportPage() {
  const role = lireSession()?.utilisateur.role
  const champFichier = useRef(null)
  const [fichier, setFichier] = useState(null)
  const [controles, setControles] = useState([])
  const [phase, setPhase] = useState('choix') // choix, envoi, traitement, fini
  const [idImport, setIdImport] = useState(null)
  const [etape, setEtape] = useState('envoi')
  const [rapport, setRapport] = useState(null)
  const [erreur, setErreur] = useState('')
  const [survol, setSurvol] = useState(false)
  const debut = useRef(0)
  const [duree, setDuree] = useState(0)

  // Suivi du traitement : on interroge l'API chaque seconde jusqu'à la fin de l'ETL
  useEffect(() => {
    if (phase !== 'traitement') return undefined
    let annule = false
    let minuteur
    const suivre = async () => {
      try {
        const p = await lireProgression(idImport)
        if (annule) return
        if (p.statut === 'EN_COURS') {
          if (p.etape) setEtape(p.etape)
          minuteur = setTimeout(suivre, INTERVALLE_SUIVI_MS)
          return
        }
        const r = await lireRapport(idImport)
        if (annule) return
        setRapport(r)
        setDuree(Math.max(1, Math.round((Date.now() - debut.current) / 1000)))
        setPhase('fini')
      } catch (e) {
        if (annule) return
        setErreur(e.message)
        setPhase('choix')
      }
    }
    minuteur = setTimeout(suivre, INTERVALLE_SUIVI_MS / 2)
    return () => {
      annule = true
      clearTimeout(minuteur)
    }
  }, [phase, idImport])

  // US-06 / US-02 : seuls l'analyste et l'administrateur importent (l'API le vérifie aussi)
  if (role && !peut(role, 'imports')) {
    return (
      <>
        <EnTetePage titre="Import des données" sousTitre="Import des fichiers CSV de KPI réseau." />
        <AccesReserve />
      </>
    )
  }

  const choisir = async (f) => {
    if (!f) return
    setErreur('')
    setRapport(null)
    setPhase('choix')
    setFichier(f)
    setControles([])
    setControles(await verifierFichier(f))
  }

  const lancer = async () => {
    setErreur('')
    setEtape('envoi')
    setPhase('envoi')
    debut.current = Date.now()
    try {
      const reponse = await envoyerFichier(fichier)
      setIdImport(reponse.id_import)
      setPhase('traitement')
    } catch (e) {
      setErreur(e.message)
      setPhase('choix')
    }
  }

  const recommencer = () => {
    setFichier(null)
    setControles([])
    setRapport(null)
    setIdImport(null)
    setPhase('choix')
    if (champFichier.current) champFichier.current.value = ''
  }

  const enCours = phase === 'envoi' || phase === 'traitement'
  const bloque = controles.length === 0 || controles.some((c) => c.bloquant)
  const pct = phase === 'fini' ? 100 : phase === 'envoi' ? avancement.envoi : enCours ? avancement[etape] ?? 50 : 0
  const statutTexte =
    phase === 'envoi'
      ? 'Envoi du fichier…'
      : phase === 'traitement'
        ? `Traitement en cours… ${etapesEtl.find((e) => e.cle === etape)?.desc ?? 'lecture, nettoyage et chargement'}`
        : phase === 'fini'
          ? `Terminé en ${duree} s`
          : 'Prêt à lancer'
  const resultat = rapport && (resultats[rapport.statut] ?? resultats.ECHEC)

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
            onDragOver={(e) => {
              e.preventDefault()
              setSurvol(true)
            }}
            onDragLeave={() => setSurvol(false)}
            onDrop={(e) => {
              e.preventDefault()
              setSurvol(false)
              if (!enCours) choisir(e.dataTransfer.files[0])
            }}
            style={{
              border: '2px dashed var(--dropline)',
              borderRadius: 14,
              background: survol ? 'var(--blue-bg)' : 'var(--drop)',
              padding: '28px 24px',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 10,
              textAlign: 'center',
              transition: 'background .2s',
            }}
          >
            <IconeImport taille={44} epaisseur={1.6} couleur="var(--c1)" />
            <span style={{ fontSize: 16, fontWeight: 600 }}>Glissez votre fichier CSV ici</span>
            <span style={{ fontSize: 13, color: 'var(--muted)' }}>Séparateur point-virgule · UTF-8 · {TAILLE_MAX_MO} Mo maximum</span>
            <input
              ref={champFichier}
              id="fichier-csv"
              type="file"
              accept=".csv,text/csv"
              className="cache"
              aria-label="Choisir un fichier CSV"
              disabled={enCours}
              onChange={(e) => choisir(e.target.files[0])}
            />
            <button type="button" className="btn2" disabled={enCours} onClick={() => champFichier.current?.click()}>
              Parcourir les fichiers
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--label)' }}>Colonnes attendues</span>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {COLONNES_OFFICIELLES.map((c) => (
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

          {fichier && (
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
              <div style={{ display: 'flex', flexDirection: 'column', gap: 2, flex: '1 1 200px', minWidth: 0 }}>
                <span style={{ fontWeight: 600, fontSize: 14, overflowWrap: 'anywhere' }}>{fichier.name}</span>
                <span style={{ fontSize: 13, color: 'var(--muted)' }}>{formaterTaille(fichier.size)}</span>
              </div>
              <button
                type="button"
                className="btn"
                onClick={lancer}
                disabled={bloque || enCours || phase === 'fini'}
                style={{ opacity: bloque || enCours || phase === 'fini' ? 0.6 : 1 }}
              >
                {enCours ? 'Traitement…' : 'Lancer le traitement'}
              </button>
            </div>
          )}

          {erreur && (
            <p role="alert" style={{ margin: 0, padding: '10px 14px', borderRadius: 12, background: 'var(--rose-bg)', color: 'var(--rose)', fontWeight: 600 }}>
              {erreur}
            </p>
          )}
        </div>

        <div className="card" style={{ flex: '1 1 280px', display: 'flex', flexDirection: 'column', gap: 6 }}>
          <h2 className="titre-carte" style={{ marginBottom: 6 }}>
            2. Vérification du format
          </h2>
          {controles.length === 0 && (
            <p style={{ margin: 0, fontSize: 14, color: 'var(--muted)' }}>Choisissez un fichier pour lancer les contrôles.</p>
          )}
          <ul aria-label="Contrôles du fichier" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
            {controles.map((c) => (
              <li
                key={c.texte}
                style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 14, padding: '10px 0', borderBottom: '1px solid var(--grid)', color: c.bloquant ? 'var(--rose)' : undefined }}
              >
                {c.ok ? <IconeValide /> : <IconeAttention />}
                {c.texte}
              </li>
            ))}
          </ul>
          {bloque && controles.length > 0 && (
            <p style={{ margin: '8px 0 0', fontSize: 13, lineHeight: 1.5 }}>{FORMAT_ATTENDU}</p>
          )}
          <p style={{ margin: '8px 0 0', fontSize: 13, color: 'var(--muted)', lineHeight: 1.5 }}>
            Un fichier qui échoue à ces contrôles est refusé avant l’ETL : la base n’est pas touchée.
          </p>
        </div>
      </section>

      <section className="card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'baseline', gap: 8 }}>
          <h2 className="titre-carte">3. Traitement ETL et rapport de qualité</h2>
          <span role="status" style={{ fontSize: 13, color: 'var(--muted)' }}>
            {statutTexte}
          </span>
        </div>
        <div
          role="progressbar"
          aria-label="Progression du traitement"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={pct}
          style={{ height: 10, borderRadius: 999, background: 'var(--grid)', overflow: 'hidden' }}
        >
          <div style={{ height: '100%', borderRadius: 999, background: '#2F6DB0', transition: 'width .4s ease', width: `${pct}%` }} />
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 10 }}>
          {etapesEtl.map((e, index) => {
            const etat = etatEtape(index, phase, etape, rapport?.statut)
            const couleur = { terminee: '#2F6DB0', active: '#3C7DC4', erreur: 'var(--c3)' }[etat]
            return (
              <div
                key={e.cle}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 10,
                  padding: '12px 14px',
                  borderRadius: 12,
                  border: '1px solid var(--border)',
                  background: etat === 'active' ? 'var(--blue-bg)' : 'var(--surface)',
                }}
              >
                <span
                  className={etat === 'active' ? 'ring' : undefined}
                  style={{
                    width: 26,
                    height: 26,
                    borderRadius: '50%',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: 13,
                    fontWeight: 700,
                    background: couleur ?? 'var(--grid)',
                    color: couleur ? '#FFFFFF' : 'var(--muted)',
                  }}
                >
                  {etat === 'terminee' ? '✓' : etat === 'erreur' ? '✕' : e.marque}
                </span>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                  <span style={{ fontWeight: 600, fontSize: 14 }}>{e.nom}</span>
                  <span style={{ fontSize: 12, color: 'var(--muted)' }}>{e.desc}</span>
                </div>
              </div>
            )
          })}
        </div>

        {phase === 'fini' && rapport && (
          <div className="fade" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
              <Pastille sev={resultat.sev}>{rapport.libelle_statut}</Pastille>
              <strong>{resultat.titre}</strong>
            </div>
            {rapport.message_erreur && <p style={{ margin: 0, color: 'var(--rose)' }}>{rapport.message_erreur}</p>}
            {rapport.statut !== 'REFUSE' && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 12 }}>
                {bilanDuRapport(rapport).map(([libelle, valeur, fond, texte]) => (
                  <div key={libelle} style={{ padding: 16, borderRadius: 12, background: fond, display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <span style={{ fontSize: 13, color: texte, fontWeight: 600 }}>{libelle}</span>
                    <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 26, fontWeight: 600, color: texte }}>{nombre(valeur)}</span>
                  </div>
                ))}
              </div>
            )}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
              <Link to={`/imports/${idImport}/rapport`} className="btn">
                Voir le rapport de qualité
              </Link>
              <button type="button" className="btn2" onClick={recommencer}>
                Importer un autre fichier
              </button>
            </div>
          </div>
        )}
      </section>

      <section className="card" style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <h2 className="titre-carte">Historique des imports</h2>
          <span style={{ fontSize: 13, color: 'var(--muted)' }}>Tous les imports, avec leur statut et leur rapport de qualité.</span>
        </div>
        <Link to="/imports" className="btn2">
          Voir l’historique
        </Link>
      </section>

      <ExportDonnees />
    </>
  )
}
