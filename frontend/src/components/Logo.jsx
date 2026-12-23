import { couleurs } from '../theme'

// Logo 01 « L'antenne conseillère » choisi par l'équipe.
// clair = version pour fond sombre (menu latéral, mode sombre).
export function LogoSymbole({ taille = 34, clair = false }) {
  const mat = clair ? '#FFFFFF' : couleurs.sidebar
  return (
    <svg width={taille} height={taille} viewBox="0 0 64 64" aria-hidden="true">
      <g fill="none" strokeLinecap="round" strokeLinejoin="round">
        <path d="M32 20 L20 54 M32 20 L44 54 M25 42 H39" stroke={mat} strokeWidth="5" />
        <path d="M25 9 Q21 15 25 21 M39 9 Q43 15 39 21" stroke={couleurs.accent} strokeWidth="3" />
        <path d="M19 5 Q12 15 19 25 M45 5 Q52 15 45 25" stroke={couleurs.rose} strokeWidth="3" />
      </g>
      <circle cx="32" cy="15" r="3.5" fill={mat} />
    </svg>
  )
}

export default function Logo({ taille = 34, clair = false, tailleTexte = 19 }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10 }} aria-label="NetAdvisor">
      <LogoSymbole taille={taille} clair={clair} />
      <span
        style={{
          fontFamily: 'Sora, Poppins, sans-serif',
          fontSize: tailleTexte,
          fontWeight: 600,
          letterSpacing: '-0.02em',
          color: clair ? '#FFFFFF' : 'var(--heading)',
        }}
      >
        net<span style={{ color: clair ? '#8DB8EA' : couleurs.accent }}>advisor</span>
      </span>
    </span>
  )
}
