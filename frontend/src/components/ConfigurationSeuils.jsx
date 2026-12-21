import { useEffect, useState } from 'react'
import { creerSeuil, listerParametres, listerSeuils, modifierParametre, modifierSeuil } from '../api/seuils.js'
import { Pastille } from './commun'

// Mêmes règles que l'API (backend/app/seuils/regles.py) : sens d'alerte de chaque indicateur
const INDICATEURS = [
  { code: 'TAUX_COUPURE', libelle: 'Taux de coupure d’appels', unite: '%', sens: 'haut' },
  { code: 'DEBIT', libelle: 'Débit moyen', unite: 'Mbit/s', sens: 'bas' },
  { code: 'LATENCE', libelle: 'Latence', unite: 'ms', sens: 'haut' },
  { code: 'DISPONIBILITE', libelle: 'Disponibilité', unite: '%', sens: 'bas' },
  { code: 'TRAFIC', libelle: 'Trafic', unite: 'Go', sens: null },
]
const GRAVITES = [
  { code: 'FAIBLE', libelle: 'Faible' },
  { code: 'MOYENNE', libelle: 'Moyenne' },
  { code: 'CRITIQUE', libelle: 'Critique' },
]
const operateursPermis = (sens) =>
  sens === 'haut' ? ['>', '>='] : sens === 'bas' ? ['<', '<='] : ['>', '>=', '<', '<=']
const libelleGravite = (code) => GRAVITES.find((g) => g.code === code)?.libelle ?? code

const styleSection = { display: 'flex', flexDirection: 'column', gap: 14 }
const styleBloc = { display: 'flex', flexDirection: 'column', gap: 10, padding: 16, border: '1px solid var(--border)', borderRadius: 12 }
const styleLigne = { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }
const styleChamp = { minHeight: 40 }
const styleMessage = (fond, couleur) => ({
  margin: 0,
  padding: '10px 14px',
  borderRadius: 12,
  background: fond,
  color: couleur,
  fontSize: 14,
  fontWeight: 600,
})

// Message lisible d'une erreur de l'API (y compris les erreurs par champ des 422)
const messageErreur = (e) => (e.champs && Object.keys(e.champs).length ? Object.values(e.champs).join(' ') : e.message)

function LigneSeuil({ seuil, indicateur, envoi, onModifier }) {
  const [operateur, setOperateur] = useState(seuil.operateur)
  const [valeur, setValeur] = useState(String(seuil.valeur))
  const modifie = operateur !== seuil.operateur || Number(valeur) !== seuil.valeur
  const nom = `${indicateur.libelle} ${libelleGravite(seuil.gravite).toLowerCase()}`

  return (
    <div style={{ ...styleLigne, opacity: seuil.actif ? 1 : 0.6 }}>
      <span style={{ width: 90 }}>
        <Pastille sev={libelleGravite(seuil.gravite)} />
      </span>
      <select aria-label={`Opérateur ${nom}`} value={operateur} onChange={(e) => setOperateur(e.target.value)} disabled={!seuil.actif} style={styleChamp}>
        {operateursPermis(indicateur.sens).map((op) => (
          <option key={op} value={op}>
            {op}
          </option>
        ))}
      </select>
      <input
        aria-label={`Valeur ${nom}`}
        type="number"
        step="0.01"
        min="0"
        value={valeur}
        onChange={(e) => setValeur(e.target.value)}
        disabled={!seuil.actif}
        style={{ ...styleChamp, width: 110 }}
      />
      <span style={{ fontSize: 13, color: 'var(--muted)', width: 50 }}>{indicateur.unite}</span>
      {seuil.actif && (
        <button
          type="button"
          className="btn-petit"
          disabled={!modifie || envoi || valeur === ''}
          onClick={() => onModifier(seuil, { operateur, valeur: Number(valeur) }, `Seuil ${nom} enregistré.`)}
        >
          Enregistrer
        </button>
      )}
      <button
        type="button"
        className="btn-petit"
        disabled={envoi}
        style={seuil.actif ? { color: 'var(--rose)' } : undefined}
        onClick={() =>
          onModifier(seuil, { actif: !seuil.actif }, `Seuil ${nom} ${seuil.actif ? 'désactivé' : 'réactivé'}.`)
        }
      >
        {seuil.actif ? 'Désactiver' : 'Réactiver'}
      </button>
      {!seuil.actif && <span style={{ fontSize: 13, color: 'var(--muted)' }}>Désactivé</span>}
    </div>
  )
}

function AjoutSeuil({ envoi, onAjouter }) {
  const [indicateur, setIndicateur] = useState('TAUX_COUPURE')
  const [operateur, setOperateur] = useState('>')
  const [valeur, setValeur] = useState('')
  const [gravite, setGravite] = useState('MOYENNE')

  const changerIndicateur = (code) => {
    setIndicateur(code)
    const sens = INDICATEURS.find((i) => i.code === code).sens
    if (!operateursPermis(sens).includes(operateur)) setOperateur(operateursPermis(sens)[0])
  }

  const envoyer = (e) => {
    e.preventDefault()
    onAjouter({ indicateur, operateur, valeur: Number(valeur), gravite }, () => setValeur(''))
  }

  const sens = INDICATEURS.find((i) => i.code === indicateur).sens
  return (
    <form aria-label="Ajouter un seuil" onSubmit={envoyer} style={{ ...styleLigne, ...styleBloc, background: 'var(--bg)' }}>
      <strong style={{ width: '100%' }}>Ajouter un seuil</strong>
      <select aria-label="Indicateur" value={indicateur} onChange={(e) => changerIndicateur(e.target.value)} style={styleChamp}>
        {INDICATEURS.map((i) => (
          <option key={i.code} value={i.code}>
            {i.libelle}
          </option>
        ))}
      </select>
      <select aria-label="Opérateur" value={operateur} onChange={(e) => setOperateur(e.target.value)} style={styleChamp}>
        {operateursPermis(sens).map((op) => (
          <option key={op} value={op}>
            {op}
          </option>
        ))}
      </select>
      <input
        aria-label="Valeur"
        type="number"
        step="0.01"
        min="0"
        required
        value={valeur}
        onChange={(e) => setValeur(e.target.value)}
        style={{ ...styleChamp, width: 110 }}
      />
      <select aria-label="Gravité" value={gravite} onChange={(e) => setGravite(e.target.value)} style={styleChamp}>
        {GRAVITES.map((g) => (
          <option key={g.code} value={g.code}>
            {g.libelle}
          </option>
        ))}
      </select>
      <button type="submit" className="btn" disabled={envoi}>
        Ajouter
      </button>
    </form>
  )
}

function LigneParametre({ parametre, envoi, onModifier }) {
  const [valeur, setValeur] = useState(String(parametre.valeur))
  return (
    <div style={styleLigne}>
      <label htmlFor={`param-${parametre.code}`} style={{ flex: '1 1 320px', fontSize: 14 }}>
        {parametre.libelle}
      </label>
      <input
        id={`param-${parametre.code}`}
        type="number"
        step={parametre.code === 'NB_JOURS_HISTORIQUE' ? '1' : '0.01'}
        value={valeur}
        onChange={(e) => setValeur(e.target.value)}
        style={{ ...styleChamp, width: 110 }}
      />
      <button
        type="button"
        className="btn-petit"
        disabled={envoi || valeur === '' || Number(valeur) === parametre.valeur}
        onClick={() => onModifier(parametre, Number(valeur))}
      >
        Enregistrer
      </button>
    </div>
  )
}

// Onglet « Seuils d'alerte » de l'administration (US-22) : seuils de la détection par seuil et
// paramètres de la détection par écart à l'historique, enregistrés en base.
export default function ConfigurationSeuils() {
  const [seuils, setSeuils] = useState([])
  const [parametres, setParametres] = useState([])
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [envoi, setEnvoi] = useState(false)

  useEffect(() => {
    let actif = true
    Promise.all([listerSeuils(), listerParametres()])
      .then(([listeSeuils, listeParametres]) => {
        if (!actif) return
        setSeuils(listeSeuils)
        setParametres(listeParametres)
      })
      .catch((e) => actif && setErreur(e.message))
      .finally(() => actif && setChargement(false))
    return () => {
      actif = false
    }
  }, [])

  // Appelle l'API, affiche le message, et renvoie le résultat (null en cas d'erreur)
  const executer = async (appel, message) => {
    setErreur('')
    setConfirmation('')
    setEnvoi(true)
    try {
      const resultat = await appel()
      setConfirmation(message)
      return resultat
    } catch (e) {
      setErreur(messageErreur(e))
      return null
    } finally {
      setEnvoi(false)
    }
  }

  const changerSeuil = async (seuil, champs, message) => {
    const misAJour = await executer(() => modifierSeuil(seuil.id_seuil, champs), message)
    if (misAJour) setSeuils((liste) => liste.map((s) => (s.id_seuil === misAJour.id_seuil ? misAJour : s)))
  }

  const ajouterSeuil = async (seuil, vider) => {
    const cree = await executer(() => creerSeuil(seuil), 'Seuil ajouté.')
    if (cree) {
      setSeuils((liste) => [...liste, cree])
      vider()
    }
  }

  const changerParametre = async (parametre, valeur) => {
    const misAJour = await executer(() => modifierParametre(parametre.code, valeur), `« ${parametre.libelle} » enregistré.`)
    if (misAJour) setParametres((liste) => liste.map((p) => (p.code === misAJour.code ? misAJour : p)))
  }

  const rang = { FAIBLE: 0, MOYENNE: 1, CRITIQUE: 2 }

  return (
    <section className="card fade" style={styleSection}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
        <h2 className="titre-carte">Seuils d’alerte</h2>
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>
          Les nouvelles valeurs servent aux prochaines détections ; les anomalies déjà détectées ne changent pas. Plus la
          gravité est forte, plus le seuil doit être loin.
        </span>
      </div>

      {confirmation && (
        <p role="status" style={styleMessage('var(--violet-bg)', 'var(--violet)')}>
          {confirmation}
        </p>
      )}
      {erreur && (
        <p role="alert" style={styleMessage('var(--rose-bg)', 'var(--rose)')}>
          {erreur}
        </p>
      )}
      {chargement && <p style={{ margin: 0 }}>Chargement des seuils…</p>}

      {!chargement &&
        INDICATEURS.map((indicateur) => {
          const liste = seuils
            .filter((s) => s.indicateur === indicateur.code)
            .sort((a, b) => rang[a.gravite] - rang[b.gravite])
          if (liste.length === 0) return null
          return (
            <div key={indicateur.code} role="group" aria-label={indicateur.libelle} style={styleBloc}>
              <strong>
                {indicateur.libelle} <span style={{ fontWeight: 400, color: 'var(--muted)' }}>({indicateur.unite})</span>
              </strong>
              {liste.map((seuil) => (
                // key : la ligne repart des valeurs enregistrées après chaque réponse de l'API
                <LigneSeuil
                  key={`${seuil.id_seuil}-${seuil.operateur}-${seuil.valeur}`}
                  seuil={seuil} indicateur={indicateur} envoi={envoi} onModifier={changerSeuil} />
              ))}
            </div>
          )
        })}

      {!chargement && <AjoutSeuil envoi={envoi} onAjouter={ajouterSeuil} />}

      {!chargement && parametres.length > 0 && (
        <div role="group" aria-label="Écart à l’historique" style={styleBloc}>
          <strong>Écart à l’historique de la cellule</strong>
          {parametres.map((p) => (
            <LigneParametre key={`${p.code}-${p.valeur}`} parametre={p} envoi={envoi} onModifier={changerParametre} />
          ))}
        </div>
      )}
    </section>
  )
}
