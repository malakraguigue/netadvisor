import { useState } from 'react'
import { Link } from 'react-router-dom'
import { EnTetePage, Pastille } from '../components/commun'
import { regles, seuils, utilisateurs } from '../data/demo'

const onglets = [
  ['users', 'Utilisateurs et rôles'],
  ['seuils', 'Seuils d’alerte'],
  ['regles', 'Règles de recommandation'],
]

const styleSection = { display: 'flex', flexDirection: 'column', gap: 14 }
const styleBarre = { display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: 10 }
const champSeuil = { width: 96, minHeight: 40 }

function Utilisateurs() {
  return (
    <section className="card fade" style={styleSection}>
      <div style={styleBarre}>
        <h2 className="titre-carte">Comptes utilisateurs</h2>
        <Link to="/utilisateurs" className="btn">
          Créer un compte
        </Link>
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table>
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
            {utilisateurs.map((u) => (
              <tr key={u.identifiant} style={u.actif ? undefined : { color: 'var(--muted)' }}>
                <td style={{ fontWeight: 600 }}>{u.nom}</td>
                <td>{u.identifiant}</td>
                <td>
                  <Pastille sev={u.sev}>{u.role}</Pastille>
                </td>
                <td>{u.actif ? 'Actif' : 'Désactivé'}</td>
                <td>{u.connexion}</td>
                <td>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button type="button" className="btn-petit">
                      {u.actif ? 'Modifier' : 'Réactiver'}
                    </button>
                    {u.actif && !u.protege && (
                      <button type="button" className="btn-petit" style={{ color: 'var(--rose)' }}>
                        Désactiver
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

function Seuils() {
  return (
    <section className="card fade" style={styleSection}>
      <div style={styleBarre}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <h2 className="titre-carte">Seuils d’alerte</h2>
          <span style={{ fontSize: 13, color: 'var(--muted)' }}>Valeurs de départ issues des références du secteur, à ajuster.</span>
        </div>
        <button type="button" className="btn">
          Enregistrer
        </button>
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table>
          <thead>
            <tr>
              <th>Indicateur</th>
              <th>Seuil moyen</th>
              <th>Seuil critique</th>
              <th>Écart à l’historique</th>
              <th>Unités</th>
            </tr>
          </thead>
          <tbody>
            {seuils.map((s) => (
              <tr key={s.kpi}>
                <td style={{ fontWeight: 600 }}>{s.kpi}</td>
                {[
                  ['Seuil moyen', s.moyen],
                  ['Seuil critique', s.critique],
                  ['Écart', s.ecart],
                ].map(([nom, valeur]) => (
                  <td key={nom} style={valeur == null ? { color: 'var(--muted)' } : undefined}>
                    {valeur == null ? '—' : <input aria-label={`${nom} ${s.kpi}`} defaultValue={valeur} style={champSeuil} />}
                  </td>
                ))}
                <td style={{ color: 'var(--muted)' }}>{s.unites}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

function Regles() {
  const [inactives, setInactives] = useState({ r4: true })
  return (
    <section className="card fade" style={styleSection}>
      <div style={styleBarre}>
        <h2 className="titre-carte">Règles de recommandation</h2>
        <button type="button" className="btn">
          Ajouter une règle
        </button>
      </div>
      {regles.map((r) => {
        const active = !inactives[r.id]
        return (
          <div
            key={r.id}
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              alignItems: 'center',
              gap: 16,
              padding: 16,
              border: '1px solid var(--border)',
              borderRadius: 12,
              opacity: active ? 1 : 0.6,
              transition: 'opacity .2s',
            }}
          >
            <div style={{ flex: '1 1 220px', display: 'flex', flexDirection: 'column', gap: 4 }}>
              <span className="lbl">Si</span>
              <span style={{ fontSize: 14, fontWeight: 600 }}>{r.cond}</span>
            </div>
            <div style={{ flex: '1 1 200px', display: 'flex', flexDirection: 'column', gap: 4 }}>
              <span className="lbl">Cause probable</span>
              <span style={{ fontSize: 14 }}>{r.cause}</span>
            </div>
            <div style={{ flex: '2 1 260px', display: 'flex', flexDirection: 'column', gap: 4 }}>
              <span className="lbl" style={{ color: 'var(--violet)' }}>
                Action proposée
              </span>
              <span style={{ fontSize: 14 }}>{r.action}</span>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={active}
              aria-label={`Activer la règle : ${r.cause}`}
              onClick={() => setInactives((s) => ({ ...s, [r.id]: active }))}
              style={{
                flex: 'none',
                width: 52,
                height: 30,
                borderRadius: 999,
                border: 0,
                padding: 3,
                cursor: 'pointer',
                transition: 'background .2s',
                background: active ? '#2F6DB0' : 'var(--border2)',
                display: 'flex',
                justifyContent: active ? 'flex-end' : 'flex-start',
              }}
            >
              <span style={{ width: 24, height: 24, borderRadius: '50%', background: '#FFFFFF', display: 'block' }} />
            </button>
          </div>
        )
      })}
    </section>
  )
}

export default function AdministrationPage() {
  const [onglet, setOnglet] = useState('users')
  return (
    <>
      <EnTetePage
        titre="Administration"
        sousTitre="Comptes, seuils d’alerte et règles de recommandation, modifiables sans toucher au code."
      />
      <div
        role="tablist"
        aria-label="Sections d’administration"
        style={{ display: 'flex', flexWrap: 'wrap', gap: 4, borderBottom: '1px solid var(--border)' }}
      >
        {onglets.map(([cle, libelle]) => {
          const actif = cle === onglet
          return (
            <button
              key={cle}
              type="button"
              role="tab"
              aria-selected={actif}
              onClick={() => setOnglet(cle)}
              style={{
                minHeight: 44,
                padding: '0 18px',
                border: 0,
                background: 'transparent',
                fontFamily: 'inherit',
                fontSize: 14,
                fontWeight: 600,
                cursor: 'pointer',
                color: actif ? 'var(--heading)' : 'var(--muted)',
                borderBottom: `3px solid ${actif ? '#2F6DB0' : 'transparent'}`,
              }}
            >
              {libelle}
            </button>
          )
        })}
      </div>
      {onglet === 'users' && <Utilisateurs />}
      {onglet === 'seuils' && <Seuils />}
      {onglet === 'regles' && <Regles />}
    </>
  )
}
