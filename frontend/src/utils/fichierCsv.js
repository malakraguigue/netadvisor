// Contrôles faits dans le navigateur avant l'envoi (US-06). L'API refait les siens :
// ceux-ci évitent seulement d'envoyer un fichier dont on sait déjà qu'il sera refusé.

// Mêmes colonnes que backend/app/etl/lecture.py (COLONNES_OBLIGATOIRES)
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

export const TAILLE_MAX_OCTETS = 50 * 1024 * 1024

export function formaterTaille(octets) {
  if (octets < 1024) return `${octets} o`
  if (octets < 1024 * 1024) return `${(octets / 1024).toFixed(1).replace('.', ',')} Ko`
  return `${(octets / (1024 * 1024)).toFixed(1).replace('.', ',')} Mo`
}

// Lit le début du fichier (la ligne d'en-tête suffit)
async function lireEntete(fichier) {
  const debut = await fichier.slice(0, 64 * 1024).text()
  return debut.replace(/^\uFEFF/, '').split(/\r?\n/)[0]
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
    texte: `Taille ${formaterTaille(fichier.size)}${tailleOk ? ', sous' : ', au-dessus de'} la limite de 50 Mo`,
  })
  if (!extensionOk) return controles

  const entete = await lireEntete(fichier)
  const separateurOk = entete.includes(';')
  controles.push({
    ok: separateurOk,
    bloquant: !separateurOk,
    texte: separateurOk ? 'Séparateur détecté : point-virgule' : 'Séparateur attendu : point-virgule (;)',
  })
  if (!separateurOk) return controles

  const colonnes = entete.split(';').map((c) => c.trim().toLowerCase())
  const manquantes = COLONNES_CSV.filter((c) => !colonnes.includes(c))
  const enTrop = colonnes.filter((c) => c && !COLONNES_CSV.includes(c))
  controles.push({
    ok: manquantes.length === 0,
    bloquant: manquantes.length > 0,
    texte:
      manquantes.length === 0
        ? `${COLONNES_CSV.length} colonnes attendues présentes`
        : `Colonnes manquantes : ${manquantes.join(', ')}`,
  })
  if (enTrop.length > 0) {
    controles.push({ ok: false, bloquant: false, texte: `Colonnes ignorées par l’ETL : ${enTrop.join(', ')}` })
  }
  return controles
}
