import { useEffect, useState } from 'react'
import {
  Alert, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TablePagination, TableRow, Typography,
} from '@mui/material'
import { listerRejets } from '../api/imports.js'

const TAILLE_PAGE = 25

// Lignes rejetées d'un import avec leur motif (US-14 / SCRUM-35), dans le rapport de qualité
export default function LignesRejetees({ idImport, total }) {
  const [page, setPage] = useState(0)
  const [rejets, setRejets] = useState([])
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    let actuel = true
    listerRejets(idImport, page * TAILLE_PAGE, TAILLE_PAGE)
      .then((lignes) => {
        if (!actuel) return
        setRejets(lignes)
        setErreur('')
      })
      .catch((e) => actuel && setErreur(e.message))
    return () => { actuel = false }
  }, [idImport, page])

  return (
    <Paper sx={{ p: 2 }}>
      <Typography variant="h6" component="h2">Lignes rejetées</Typography>
      {erreur && <Alert severity="error">{erreur}</Alert>}
      <TableContainer>
        <Table size="small" aria-label="Lignes rejetées">
          <TableHead>
            <TableRow>
              <TableCell>Ligne</TableCell>
              <TableCell>Motif</TableCell>
              <TableCell>Contenu du fichier</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rejets.map((rejet) => (
              <TableRow key={rejet.numero_ligne}>
                <TableCell>{rejet.numero_ligne}</TableCell>
                <TableCell>{rejet.motif}</TableCell>
                <TableCell sx={{ fontFamily: 'monospace' }}>{rejet.contenu_brut}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      <TablePagination
        component="div"
        count={total}
        page={page}
        onPageChange={(_, nouvelle) => setPage(nouvelle)}
        rowsPerPage={TAILLE_PAGE}
        rowsPerPageOptions={[TAILLE_PAGE]}
        labelDisplayedRows={({ from, to, count }) => `${from} à ${to} sur ${count}`}
        getItemAriaLabel={(type) => (type === 'next' ? 'Page suivante' : 'Page précédente')}
      />
    </Paper>
  )
}
