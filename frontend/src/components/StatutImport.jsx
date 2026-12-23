import { Chip } from '@mui/material'

const COULEURS = { REUSSI: 'success', PARTIEL: 'warning', REFUSE: 'error', ECHEC: 'error', EN_COURS: 'info' }

export default function StatutImport({ statut, libelle }) {
  return <Chip size="small" label={libelle || statut} color={COULEURS[statut] || 'default'} />
}
