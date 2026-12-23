import { LogoSymbole } from './Logo'

// Grand fond animé de la page de connexion : grille d'hexagones, cellules qui s'allument,
// liens qui convergent vers NetAdvisor et une cellule en alerte (repris du prototype).
const HEXAGONE = '0.00,-37.00 32.04,-18.50 32.04,18.50 0.00,37.00 -32.04,18.50 -32.04,-18.50'
const CENTRE = [658.2, 420]
const SOURCES = [
  [485.0, 120],
  [866.0, 300],
  [762.1, 600],
  [554.2, 720],
  [727.4, 780],
  [415.7, 240],
  [450.3, 540],
]
const ALERTE = [796.7, 180]

// Générateur pseudo-aléatoire fixe : le dessin est le même à chaque affichage
function aleatoire(graine) {
  let s = graine
  return () => {
    s = (s * 16807) % 2147483647
    return s / 2147483647
  }
}

const hasard = aleatoire(42)
const CELLULES = []
const ALLUMEES = []
for (let ligne = 0; ligne <= 15; ligne += 1) {
  const decalage = ligne % 2 ? 34.64 : 0
  for (let col = 0; col < 14; col += 1) {
    const x = Math.round((decalage + col * 69.28) * 10) / 10
    const y = ligne * 60
    CELLULES.push([x, y])
    if (hasard() < 0.27) ALLUMEES.push([x, y, (hasard() * 6).toFixed(1)])
  }
}

export default function SceneReseau() {
  const [cx, cy] = CENTRE
  return (
    <svg
      viewBox="0 0 900 900"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
      style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}
    >
      <defs>
        <polygon id="hx" points={HEXAGONE} />
      </defs>

      <g style={{ fill: 'var(--hexbase)' }}>
        {CELLULES.map(([x, y]) => (
          <use key={`${x}-${y}`} href="#hx" x={x} y={y} />
        ))}
      </g>
      <g style={{ fill: 'var(--c1)' }}>
        {ALLUMEES.map(([x, y, d]) => (
          <use key={`${x}-${y}`} href="#hx" x={x} y={y} className="lv" style={{ animationDelay: `-${d}s` }} />
        ))}
      </g>

      <g style={{ stroke: 'var(--c1)' }} strokeWidth="2.4" fill="none">
        {SOURCES.map(([x, y], i) => (
          <line key={i} className="flow" x1={x} y1={y} x2={cx} y2={cy} style={{ animationDelay: `-${i * 0.3}s` }} />
        ))}
      </g>
      {SOURCES.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r="6" style={{ fill: 'var(--c1)' }} />
      ))}

      <line className="flow" x1={ALERTE[0]} y1={ALERTE[1]} x2={cx} y2={cy} stroke="#C4707A" strokeWidth="3" />
      <use href="#hx" x={ALERTE[0]} y={ALERTE[1]} style={{ fill: '#C4707A' }} />
      <circle className="ring" cx={ALERTE[0]} cy={ALERTE[1]} r="26" fill="none" stroke="#C4707A" strokeWidth="3" />
      <text
        x={ALERTE[0]}
        y={ALERTE[1] - 50}
        textAnchor="middle"
        fontFamily="Poppins, sans-serif"
        fontSize="15"
        fontWeight="600"
        style={{ fill: 'var(--rose)' }}
      >
        TNG-0412-A
      </text>

      <circle
        className="ring"
        cx={cx}
        cy={cy}
        r="44"
        fill="none"
        stroke="#3C7DC4"
        strokeWidth="3"
        style={{ animationDelay: '-1.2s' }}
      />
      <circle cx={cx} cy={cy} r="44" fill="#2F6DB0" />
      <svg x={cx - 26} y={cy - 28} width="52" height="52" viewBox="0 0 64 64">
        <LogoSymbole taille={64} clair />
      </svg>
      <text
        x={cx}
        y={cy + 74}
        textAnchor="middle"
        fontFamily="Poppins, sans-serif"
        fontSize="17"
        fontWeight="600"
        style={{ fill: 'var(--heading)' }}
      >
        NetAdvisor
      </text>
    </svg>
  )
}
