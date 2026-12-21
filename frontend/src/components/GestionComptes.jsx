import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { modifierCompte } from '../api/comptes.js'
import { listerUtilisateurs } from '../api/utilisateurs.js'
import { lireSession } from '../session'
import { formaterDate } from '../utils/format.js'
import { ROLES, libelleRole } from '../utils/roles.js'
import { Pastille } from './commun'

// Couleur de la pastille selon le rôle (comme le prototype)
const couleurRole = { ADMIN: 'Critique', RESPONSABLE: 'Moyenne', ANALYSTE: 'Faible' }

const styleSection = { display: 'flex', flexDirection: 'column', gap: 14 }
const styleBarre = { display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 10 }
const stylePanneau = {
  display: 'flex',
  flexDirection: 'column',
  gap: 12,
  padding: 16,
  border: '1px solid var(--border2)',
  borderRadius: 12,
  background: 'var(--bg)',
}
const styleMessage = (fond, couleur) => ({
  margin: 0,
  padding: '10px 14px',
  borderRadius: 12,
  background: fond,
  color: couleur,
  fontSize: 14,
  fontWeight: 600,
})

// Formulaire « Modifier » : nom complet et rôle (l'identifiant ne change pas)
function FormulaireModification({ compte, estMoi, onEnregistrer, onAnnuler, envoi }) {
  const [nomComplet, setNomComplet] = useState(compte.nom_complet)
  const [role, setRole] = useState(compte.role)
  const envoyer = (e) => {
    e.preventDefault()
    onEnregistrer({ nom_complet: nomComplet, role })
  }
  return (
    <form role="dialog" aria-label={`Modifier le compte ${compte.nom_utilisateur}`} onSubmit={envoyer} style={stylePanneau}>
      <strong>Modifier le compte « {compte.nom_utilisateur} »</strong>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
        <label style={{ flex: '1 1 220px', display: 'flex', flexDirection: 'column', gap: 6 }}>
          Nom complet
          <input required maxLength={100} value={nomComplet} onChange={(e) => setNomComplet(e.target.value)} style={{ minHeight: 40 }} />
        </label>
        <label style={{ flex: '1 1 200px', display: 'flex', flexDirection: 'column', gap: 6 }}>
          Rôle
          <select value={role} onChange={(e) => setRole(e.target.value)} disabled={estMoi} style={{ minHeight: 40 }}>
            {ROLES.map((r) => (
              <option key={r.code} value={r.code}>
                {r.libelle}
              </option>
            ))}
          </select>
        </label>
      </div>
      {estMoi && (
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>Vous ne pouvez pas changer votre propre rôle.</span>
      )}
      <div style={{ display: 'flex', gap: 8 }}>
        <button type="submit" className="btn" disabled={envoi}>
          Enregistrer
        </button>
        <button type="button" className="btn-petit" onClick={onAnnuler}>
          Annuler
        </button>
      </div>
    </form>
  )
}

// Confirmation avant de désactiver : le compte ne pourra plus se connecter
function ConfirmationDesactivation({ compte, onConfirmer, onAnnuler, envoi }) {
  return (
    <div role="dialog" aria-label={`Désactiver le compte ${compte.nom_utilisateur}`} style={stylePanneau}>
      <strong>Désactiver le compte « {compte.nom_utilisateur} » ?</strong>
      <span style={{ fontSize: 14, color: 'var(--label)' }}>
        {compte.nom_complet} ne pourra plus se connecter. Le compte et son historique sont conservés : vous pourrez le
        réactiver.
      </span>
      <div style={{ display: 'flex', gap: 8 }}>
        <button type="button" className="btn" onClick={onConfirmer} disabled={envoi} style={{ background: 'var(--rose)' }}>
          Confirmer la désactivation
        </button>
        <button type="button" className="btn-petit" onClick={onAnnuler}>
          Annuler
        </button>
      </div>
    </div>
  )
}

// Onglet « Utilisateurs et rôles » de l'administration : liste des comptes, modification,
// désactivation et réactivation (US-04). La création reste sur la page /utilisateurs (US-03).
export default function GestionComptes() {
  const [comptes, setComptes] = useState([])
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')
  const [confirmation, setConfirmation] = useState('')
  // { type: 'modifier' | 'desactiver', compte }
  const [action, setAction] = useState(null)
  const [envoi, setEnvoi] = useState(false)

  const monId = lireSession()?.utilisateur?.id_utilisateur

  useEffect(() => {
    let actif = true
    listerUtilisateurs()
      .then((liste) => actif && setComptes(liste))
      .catch((e) => actif && setErreur(e.message))
      .finally(() => actif && setChargement(false))
    return () => {
      actif = false
    }
  }, [])

  const enregistrer = async (compte, champs, message) => {
    setErreur('')
    setConfirmation('')
    setEnvoi(true)
    try {
      const misAJour = await modifierCompte(compte.id_utilisateur, champs)
      setComptes((liste) => liste.map((c) => (c.id_utilisateur === misAJour.id_utilisateur ? misAJour : c)))
      setConfirmation(message)
      setAction(null)
    } catch (e) {
      setErreur(e.champs && Object.keys(e.champs).length ? Object.values(e.champs).join(' ') : e.message)
    } finally {
      setEnvoi(false)
    }
  }

  return (
    <section className="card fade" style={styleSection}>
      <div style={styleBarre}>
        <h2 className="titre-carte">Comptes utilisateurs</h2>
        <Link to="/utilisateurs" className="btn">
          Créer un compte
        </Link>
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

      {action?.type === 'modifier' && (
        <FormulaireModification
          key={action.compte.id_utilisateur}
          compte={action.compte}
          estMoi={action.compte.id_utilisateur === monId}
          envoi={envoi}
          onAnnuler={() => setAction(null)}
          onEnregistrer={(champs) =>
            enregistrer(action.compte, champs, `Le compte « ${action.compte.nom_utilisateur} » a été modifié.`)
          }
        />
      )}
      {action?.type === 'desactiver' && (
        <ConfirmationDesactivation
          compte={action.compte}
          envoi={envoi}
          onAnnuler={() => setAction(null)}
          onConfirmer={() =>
            enregistrer(action.compte, { actif: false }, `Le compte « ${action.compte.nom_utilisateur} » a été désactivé.`)
          }
        />
      )}

      <div style={{ overflowX: 'auto' }}>
        <table aria-label="Comptes utilisateurs">
          <thead>
            <tr>
              <th>Nom</th>
              <th>Identifiant</th>
              <th>Rôle</th>
              <th>Statut</th>
              <th>Dernière connexion</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {chargement && (
              <tr>
                <td colSpan={6}>Chargement des comptes…</td>
              </tr>
            )}
            {comptes.map((u) => {
              const estMoi = u.id_utilisateur === monId
              return (
                <tr key={u.id_utilisateur} style={u.actif ? undefined : { color: 'var(--muted)' }}>
                  <td style={{ fontWeight: 600 }}>
                    {u.nom_complet}
                    {estMoi && <span style={{ fontWeight: 400, color: 'var(--muted)' }}> (vous)</span>}
                  </td>
                  <td>{u.nom_utilisateur}</td>
                  <td>
                    <Pastille sev={couleurRole[u.role]}>{libelleRole(u.role)}</Pastille>
                  </td>
                  <td>{u.actif ? 'Actif' : 'Désactivé'}</td>
                  <td>{formaterDate(u.derniere_connexion)}</td>
                  <td>
                    <div style={{ display: 'flex', gap: 6 }}>
                      {u.actif ? (
                        <button
                          type="button"
                          className="btn-petit"
                          aria-label={`Modifier ${u.nom_utilisateur}`}
                          onClick={() => setAction({ type: 'modifier', compte: u })}
                        >
                          Modifier
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="btn-petit"
                          aria-label={`Réactiver ${u.nom_utilisateur}`}
                          disabled={envoi}
                          onClick={() => enregistrer(u, { actif: true }, `Le compte « ${u.nom_utilisateur} » a été réactivé.`)}
                        >
                          Réactiver
                        </button>
                      )}
                      {u.actif && !estMoi && (
                        <button
                          type="button"
                          className="btn-petit"
                          aria-label={`Désactiver ${u.nom_utilisateur}`}
                          style={{ color: 'var(--rose)' }}
                          onClick={() => setAction({ type: 'desactiver', compte: u })}
                        >
                          Désactiver
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              )
            })}
            {!chargement && !erreur && comptes.length === 0 && (
              <tr>
                <td colSpan={6}>Aucun compte.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
