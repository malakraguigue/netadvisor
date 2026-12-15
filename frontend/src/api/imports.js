import { requete, telecharger } from './client.js'

export const listerImports = () => requete('/imports')

export const lireRapport = (idImport) => requete(`/imports/${idImport}/rapport`)

export const exporterRapportCsv = (idImport) =>
  telecharger(`/imports/${idImport}/rapport.csv`, `rapport_import_${idImport}.csv`)
