// Contrôles faits dans le navigateur avant l'envoi (US-07). L'API refait les siens
// (backend/app/etl/lecture.py) : ceux-ci évitent d'envoyer un fichier dont on sait déjà qu'il sera
// refusé, en particulier un fichier trop gros (refusé avant tout envoi lourd).

// Noms utilisés par l'ETL et la base, mêmes que backend/app/etl/lecture.py (COLONNES_OBLIGATOIRES)
export const COLONNES_CSV = [
  'date_mesure',
  'code_cellule',
  'code_site',
  'nom_region',
  'trafic_go',
  'taux_coupure_pct',
  'debit_mbps',
  'latence_ms',
  'disponibilite_pct',
]

// En-tête officiel du fichier (RG-IMP-02), dans le même ordre que COLONNES_CSV.
// Les deux écritures sont acceptées, comme dans l'API.
export const COLONNES_OFFICIELLES = [
  'date',
  'cellule',
  'site',
  'region',
  'trafic',
  'taux_coupure',
  'debit',
  'latence',
  'disponibilite',
]

export const TAILLE_MAX_MO = 20 // RG-IMP-01
export const TAILLE_MAX_OCTETS = TAILLE_MAX_MO * 1024 * 1024

export const FORMAT_ATTENDU = `Format attendu : fichier CSV encodé en UTF-8, séparateur point-virgule (;), en-tête ${COLONNES_OFFICIELLES.join(';')}.`

const AUTRES_SEPARATEURS = [
  [',', 'la virgule (,)'],
  ['\t', 'la tabulation'],
  ['|', 'la barre verticale (|)'],
]

export function formaterTaille(octets) {
  if (octets < 1024) return `${octets} o`
  if (octets < 1024 * 1024) return `${(octets / 1024).toFixed(1).replace('.', ',')} Ko`
  return `${(octets / (1024 * 1024)).toFixed(1).replace('.', ',')} Mo`
}

// « Région », « REGION » et « region » donnent « region » (RG-IMP-02 : casse et accents tolérés)
export function normaliserNom(nom) {
  return nom
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .trim()
    .toLowerCase()
    .replace(/-/g, ' ')
    .split(/\s+/)
    .filter(Boolean)
    .join('_')
}

// Lit le début du fichier : l'en-tête et les premières lignes suffisent
async function lireDebut(fichier) {
  const debut = await fichier.slice(0, 64 * 1024).text()
  return debut.replace(/^\uFEFF/, '')
}

// Problème de format repéré au début du fichier (faux CSV, séparateur), ou null
function problemeDeFormat(debut) {
  const premier = debut.trimStart()[0]
  if (premier === '{' || premier === '[') return 'Format non reconnu : le contenu ressemble à du JSON, pas à un fichier CSV'
  if (premier === '<') return 'Format non reconnu : le contenu ressemble à du HTML ou du XML, pas à un fichier CSV'
  const entete = debut.trimStart().split(/\r?\n/)[0]
  if (entete.includes(';')) return null
  const autre = AUTRES_SEPARATEURS.find(([separateur]) => entete.includes(separateur))
  if (autre) return `Séparateur non reconnu : le fichier utilise ${autre[1]}, le séparateur attendu est le point-virgule (;)`
  return 'Format non reconnu : la première ligne n’est pas un en-tête de colonnes séparées par des points-virgules'
}

// Renvoie la liste des contrôles : { ok, texte, bloquant }
export async function verifierFichier(fichier) {
  const controles = []
  const extensionOk = fichier.name.toLowerCase().endsWith('.csv')
  controles.push({
    ok: extensionOk,
    bloquant: !extensionOk,
    texte: extensionOk ? 'Extension .csv' : 'Le fichier doit avoir l’extension .csv',
  })

  if (fichier.size === 0) {
    controles.push({ ok: false, bloquant: true, texte: 'Le fichier est vide' })
    return controles
  }
  const tailleOk = fichier.size <= TAILLE_MAX_OCTETS
  controles.push({
    ok: tailleOk,
    bloquant: !tailleOk,
    texte: `Taille ${formaterTaille(fichier.size)}${tailleOk ? ', sous' : ', au-dessus de'} la limite de ${TAILLE_MAX_MO} Mo`,
  })
  if (!extensionOk || !tailleOk) return controles

  const debut = await lireDebut(fichier)
  if (!debut.trim()) {
    controles.push({ ok: false, bloquant: true, texte: 'Le fichier est vide' })
    return controles
  }
  const probleme = problemeDeFormat(debut)
  controles.push({
    ok: !probleme,
    bloquant: Boolean(probleme),
    texte: probleme ?? 'Séparateur détecté : point-virgule',
  })
  if (probleme) return controles

  const [entete, ...lignes] = debut.trimStart().split(/\r?\n/)
  const colonnes = entete.split(';').map(normaliserNom)
  const presente = (i) => colonnes.includes(COLONNES_CSV[i]) || colonnes.includes(COLONNES_OFFICIELLES[i])
  const manquantes = COLONNES_OFFICIELLES.filter((_, i) => !presente(i))
  const enTrop = colonnes.filter((c) => c && !COLONNES_CSV.includes(c) && !COLONNES_OFFICIELLES.includes(c))
  const pluriel = manquantes.length > 1 ? 's' : ''
  controles.push({
    ok: manquantes.length === 0,
    bloquant: manquantes.length > 0,
    texte:
      manquantes.length === 0
        ? `${COLONNES_CSV.length} colonnes attendues présentes`
        : `Colonne${pluriel} manquante${pluriel} : ${manquantes.join(', ')}`,
  })
  if (enTrop.length > 0) {
    controles.push({ ok: false, bloquant: false, texte: `Colonnes ignorées par l’ETL : ${enTrop.join(', ')}` })
  }
  if (manquantes.length === 0 && !lignes.some((ligne) => ligne.trim())) {
    controles.push({ ok: false, bloquant: true, texte: 'Aucune ligne de données (seulement l’en-tête)' })
  }
  return controles
}
