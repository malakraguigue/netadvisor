import { useEffect, useState } from 'react'
import { EnTetePage } from '../components/commun'

import {
  genererRecommandations,
  listerRecommandations,
  modifierStatut
} from '../api/recommandations'

const options = [
  ['A_TRAITER', 'À traiter'],
  ['EN_COURS', 'En cours'],
  ['TRAITEE', 'Traitée']
]

export default function RecommandationsPage() {

  const [lignes, setLignes] = useState([])
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')
  const [message, setMessage] = useState('')
  const [filtre, setFiltre] = useState('')
  const [priorite, setPriorite] = useState('')

  useEffect(() => {
    let actif = true

    listerRecommandations()
      .then(data => {
        if (actif) setLignes(data)
      })
      .catch(e => {
        if (actif) setErreur(e.message)
      })
      .finally(() => {
        if (actif) setChargement(false)
      })

    return () => {
      actif = false
    }
  }, [])

  async function generer() {
    setChargement(true)
    setErreur('')
    setMessage('')

    try {
      const resultat = await genererRecommandations()

      setLignes(await listerRecommandations())

      setMessage(
        `${resultat.nombre_cree} nouvelle(s) recommandation(s).`
      )

    } catch (e) {
      setErreur(e.message)
    } finally {
      setChargement(false)
    }
  }

  async function changer(id, statut) {
    setChargement(true)
    setErreur('')
    setMessage('')

    try {
      const miseAJour = await modifierStatut(id, statut)

      setLignes(prev =>
        prev.map(r =>
          r.id_reco === id ? miseAJour : r
        )
      )

      setMessage('Statut enregistré.')

    } catch (e) {
      setErreur(e.message)
    } finally {
      setChargement(false)
    }
  }

  const visibles = lignes.filter(r =>
    (!filtre || r.statut === filtre) &&
    (!priorite || r.priorite === priorite)
  )

  return (
    <>
      <EnTetePage
        titre="Recommandations"
        sousTitre="Causes probables et actions associées aux anomalies."
      />

      <section
        className="card"
        style={{
          display: 'flex',
          gap: 12,
          flexWrap: 'wrap'
        }}
      >
        <button
          className="btn2"
          disabled={chargement}
          onClick={generer}
        >
          Générer les recommandations
        </button>

        <select
          aria-label="Filtrer par statut"
          value={filtre}
          onChange={e => setFiltre(e.target.value)}
        >
          <option value="">Tous les statuts</option>

          {options.map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>

        <select
          aria-label="Filtrer par priorité"
          value={priorite}
          onChange={e => setPriorite(e.target.value)}
        >
          <option value="">Toutes les priorités</option>

          {['HAUTE', 'MOYENNE', 'BASSE'].map(v => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>
      </section>

      {erreur && <p role="alert">{erreur}</p>}

      {message && <p role="status">{message}</p>}

      {chargement && <p>Chargement…</p>}

      {!chargement && !erreur && visibles.length === 0 && (
        <p>Aucune recommandation à afficher.</p>
      )}

      <section
        style={{
          display: 'flex',
          flexDirection: 'column',
          gap: 14
        }}
      >
        {visibles.map(r => (
          <article className="card" key={r.id_reco}>

            <h2>
              {r.indicateur} · {r.valeur_observee}
            </h2>

            <p>
              Cellule : {r.code_cellule}
              {' · '}
              Site : {r.code_site}
            </p>

            <p>
              Gravité : {r.gravite}
              {' · '}
              Priorité : {r.priorite}
            </p>

            <p>
              <strong>Cause probable :</strong>
              {' '}{r.cause_probable}
            </p>

            <p>
              <strong>Action recommandée :</strong>
              {' '}{r.action_recommandee}
            </p>

            <label>
              Statut :

              <select
                disabled={chargement}
                value={r.statut}
                onChange={e =>
                  changer(r.id_reco, e.target.value)
                }
              >
                {options.map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </label>

          </article>
        ))}
      </section>
    </>
  )
}