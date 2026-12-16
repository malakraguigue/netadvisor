import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { seConnecter } from '../api/auth.js'
import Logo from '../components/Logo'
import SceneReseau from '../components/SceneReseau'
import { BoutonMode } from '../components/commun'
import { IconeCacher, IconeVoir } from '../components/icons'
import { useMode } from '../mode/modeContext'
import { accueilDuRole } from '../navigation'
import { lireSession, ouvrirSession } from '../session'

const etapes = [
  { n: '1', couleur: '#2F6DB0', titre: 'Import', detail: 'kpi_reseau_2026-12-05.csv · 48 312 lignes nettoyées', delai: '0s' },
  { n: '2', couleur: '#C4707A', titre: 'Anomalie critique', detail: 'TNG-0412-A · taux de coupure 4,7 % (seuil 2 %)', delai: '-6s' },
  { n: '3', couleur: '#8B6A9F', titre: 'Recommandation', detail: 'Prévoir une extension de capacité', delai: '-3s' },
]

const chiffres = [
  ['< 1 min', 'pour traiter un fichier de 50 000 lignes'],
  ['3', 'niveaux de gravité : faible, moyenne, critique'],
  ['100 %', 'des anomalies livrées avec une recommandation'],
]

const styleEtape = {
  display: 'flex',
  alignItems: 'center',
  gap: 14,
  padding: '12px 16px',
  borderRadius: 14,
  background: 'var(--glass)',
  border: '1px solid var(--border)',
  backdropFilter: 'blur(6px)',
}

const styleMessage = (fond, couleur) => ({
  margin: 0,
  padding: '10px 14px',
  borderRadius: 12,
  background: fond,
  color: couleur,
  fontSize: 14,
  fontWeight: 600,
  lineHeight: 1.45,
})

export default function LoginPage() {
  const navigate = useNavigate()
  const { mode, basculer } = useMode()
  const location = useLocation()
  const [identifiant, setIdentifiant] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [voirMdp, setVoirMdp] = useState(false)
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

  // Message transmis par une session expirée ou terminée (useSuiviSession)
  const information = location.state?.message

  const envoyer = async (e) => {
    e.preventDefault()
    setErreur('')
    setEnvoi(true)
    try {
      const session = await seConnecter(identifiant.trim(), motDePasse)
      ouvrirSession(session)
      navigate(accueilDuRole(session.utilisateur.role), { replace: true })
    } catch (err) {
      // 401 : « Identifiant ou mot de passe incorrect. » ; 403 : compte désactivé ; 0 : API arrêtée
      setErreur(err.message)
      setMotDePasse('')
      setEnvoi(false)
    }
  }

  // Déjà connecté : directement vers l'espace de son rôle
  const sessionOuverte = lireSession()
  if (sessionOuverte) return <Navigate to={accueilDuRole(sessionOuverte.utilisateur.role)} replace />

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexWrap: 'wrap' }}>
      {/* Partie gauche : présentation animée */}
      <section
        style={{ flex: '1.5 1 620px', position: 'relative', minHeight: '100vh', background: 'var(--stage)', overflow: 'hidden' }}
      >
        <SceneReseau />
        <div
          style={{
            position: 'absolute',
            inset: 0,
            background: 'linear-gradient(90deg, var(--fade) 0%, var(--fade) 42%, transparent 80%)',
          }}
        />
        <div
          style={{
            position: 'relative',
            minHeight: '100vh',
            boxSizing: 'border-box',
            padding: '40px 56px 44px',
            display: 'flex',
            flexDirection: 'column',
            gap: 26,
          }}
        >
          <Logo clair={mode === 'dark'} tailleTexte={21} />

          <div className="rise" style={{ marginTop: 'auto', display: 'flex', flexDirection: 'column', gap: 18, maxWidth: 600 }}>
            <span
              style={{
                alignSelf: 'flex-start',
                padding: '6px 12px',
                borderRadius: 999,
                background: 'var(--violet-bg)',
                color: 'var(--violet)',
                fontSize: 13,
                fontWeight: 600,
              }}
            >
              Plateforme d&apos;analyse des données télécoms
            </span>
            <h2 style={{ fontSize: 48, lineHeight: 1.08, fontWeight: 600, color: 'var(--heading)' }}>
              Votre réseau parle.
              <br />
              <span style={{ color: 'var(--c1)' }}>NetAdvisor l&apos;écoute.</span>
            </h2>
            <p style={{ margin: 0, fontSize: 16, lineHeight: 1.6, color: 'var(--label)', maxWidth: 470 }}>
              Des fichiers CSV de KPI aux actions à mener : import, nettoyage, détection des anomalies et
              recommandations, dans une seule plateforme.
            </p>
          </div>

          <div role="list" aria-label="Exemple de traitement" style={{ display: 'flex', flexDirection: 'column', gap: 10, maxWidth: 440 }}>
            {etapes.map((e) => (
              <div key={e.n} role="listitem" className="cy" style={{ ...styleEtape, animationDelay: e.delai }}>
                <span
                  style={{
                    width: 30,
                    height: 30,
                    flex: 'none',
                    borderRadius: 9,
                    background: e.couleur,
                    color: '#FFFFFF',
                    fontFamily: 'Poppins, sans-serif',
                    fontWeight: 600,
                    fontSize: 14,
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  {e.n}
                </span>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                  <span style={{ fontSize: 14, fontWeight: 600, color: 'var(--heading)' }}>{e.titre}</span>
                  <span style={{ fontSize: 13, color: 'var(--muted)' }}>{e.detail}</span>
                </div>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 'auto', display: 'flex', flexWrap: 'wrap', gap: 24, maxWidth: 560 }}>
            {chiffres.map(([valeur, texte]) => (
              <div
                key={valeur}
                style={{
                  flex: '1 1 150px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 4,
                  paddingTop: 14,
                  borderTop: '2px solid var(--border2)',
                }}
              >
                <span style={{ fontFamily: 'Poppins, sans-serif', fontSize: 26, fontWeight: 600, color: 'var(--heading)' }}>
                  {valeur}
                </span>
                <span style={{ fontSize: 13, color: 'var(--muted)', lineHeight: 1.45 }}>{texte}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Partie droite : formulaire */}
      <section
        style={{ flex: '1 1 440px', display: 'flex', flexDirection: 'column', padding: 24, boxSizing: 'border-box', background: 'var(--bg)' }}
      >
        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          <BoutonMode mode={mode} basculer={basculer} />
        </div>
        <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px 0' }}>
          <form
            className="rise"
            onSubmit={envoyer}
            style={{
              width: '100%',
              maxWidth: 420,
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 22,
              padding: 36,
              boxSizing: 'border-box',
              display: 'flex',
              flexDirection: 'column',
              gap: 20,
              boxShadow: '0 24px 60px -30px rgba(14,42,71,.35)',
            }}
          >
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              <h1 style={{ fontSize: 28, fontWeight: 600, color: 'var(--heading)' }}>Connexion</h1>
              <p style={{ margin: 0, fontSize: 15, color: 'var(--muted)' }}>
                Entrez votre identifiant et votre mot de passe : vous arriverez dans l’espace de votre rôle.
              </p>
            </div>

            {information && !erreur && (
              <p role="status" style={styleMessage('var(--violet-bg)', 'var(--violet)')}>
                {information}
              </p>
            )}
            {erreur && (
              <p role="alert" style={styleMessage('var(--rose-bg)', 'var(--rose)')}>
                {erreur}
              </p>
            )}

            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <label htmlFor="login-id">Identifiant</label>
              <input
                id="login-id"
                type="text"
                placeholder="prenom.nom"
                autoComplete="username"
                required
                value={identifiant}
                onChange={(e) => setIdentifiant(e.target.value)}
                style={{ width: '100%', minHeight: 48 }}
              />
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <label htmlFor="login-pw">Mot de passe</label>
              <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
                <input
                  id="login-pw"
                  type={voirMdp ? 'text' : 'password'}
                  placeholder="Votre mot de passe"
                  autoComplete="current-password"
                  required
                  value={motDePasse}
                  onChange={(e) => setMotDePasse(e.target.value)}
                  style={{ width: '100%', minHeight: 48, paddingRight: 52 }}
                />
                <button
                  type="button"
                  onClick={() => setVoirMdp((v) => !v)}
                  aria-label={voirMdp ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                  style={{
                    position: 'absolute',
                    right: 2,
                    width: 44,
                    height: 44,
                    border: 0,
                    background: 'transparent',
                    color: 'var(--muted)',
                    cursor: 'pointer',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  {voirMdp ? <IconeCacher /> : <IconeVoir />}
                </button>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <a href="#" style={{ fontSize: 13, fontWeight: 600 }}>
                Mot de passe oublié ?
              </a>
            </div>

            <button type="submit" className="btn" disabled={envoi} style={{ minHeight: 50, fontSize: 15 }}>
              {envoi ? 'Connexion…' : 'Se connecter'}
            </button>
          </form>
        </div>
      </section>
    </div>
  )
}
