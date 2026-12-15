import { useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import {
  Alert, Button, CircularProgress, Paper, Stack, Table, TableBody, TableCell, TableContainer, TableHead,
  TableRow, Typography,
} from '@mui/material'
import AssessmentIcon from '@mui/icons-material/Assessment'
import { listerImports } from '../api/imports.js'
import StatutImport from '../components/StatutImport.jsx'
import { formaterDate } from '../utils/format.js'

// Historique des imports : chaque ligne ouvre son rapport de qualité (US-16)
export default function HistoriqueImports() {
  const [imports, setImports] = useState([])
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    listerImports()
      .then(setImports)
      .catch((e) => setErreur(e.message))
      .finally(() => setChargement(false))
  }, [])

  return (
    <Stack spacing={2}>
      <Typography variant="h5" component="h1">Historique des imports</Typography>
      {erreur && <Alert severity="error">{erreur}</Alert>}
      <TableContainer component={Paper}>
        <Table size="small" aria-label="Historique des imports">
          <TableHead>
            <TableRow>
              <TableCell>Date</TableCell>
              <TableCell>Fichier</TableCell>
              <TableCell>Importé par</TableCell>
              <TableCell>Statut</TableCell>
              <TableCell align="right">Lues</TableCell>
              <TableCell align="right">Chargées</TableCell>
              <TableCell align="right">Rejetées</TableCell>
              <TableCell />
            </TableRow>
          </TableHead>
          <TableBody>
            {chargement && (
              <TableRow><TableCell colSpan={8} align="center"><CircularProgress size={24} /></TableCell></TableRow>
            )}
            {!chargement && imports.map((imp) => (
              <TableRow key={imp.id_import} hover>
                <TableCell>{formaterDate(imp.date_import)}</TableCell>
                <TableCell>{imp.nom_fichier}</TableCell>
                <TableCell>{imp.importe_par}</TableCell>
                <TableCell><StatutImport statut={imp.statut} libelle={imp.libelle_statut} /></TableCell>
                <TableCell align="right">{imp.nb_lignes_lues}</TableCell>
                <TableCell align="right">{imp.nb_lignes_chargees}</TableCell>
                <TableCell align="right">{imp.nb_lignes_rejetees}</TableCell>
                <TableCell align="right">
                  <Button
                    size="small" startIcon={<AssessmentIcon />} component={RouterLink}
                    to={`/imports/${imp.id_import}/rapport`} aria-label={`Rapport de ${imp.nom_fichier}`}
                  >
                    Rapport
                  </Button>
                </TableCell>
              </TableRow>
            ))}
            {!chargement && !erreur && imports.length === 0 && (
              <TableRow><TableCell colSpan={8} align="center">Aucun import pour le moment.</TableCell></TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </Stack>
  )
}
