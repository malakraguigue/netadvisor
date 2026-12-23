import { useEffect, useState } from 'react'
import { Link as RouterLink, useParams } from 'react-router-dom'
import {
  Alert, Box, Button, CircularProgress, Paper, Stack, Table, TableBody, TableCell, TableRow, Typography,
} from '@mui/material'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import DownloadIcon from '@mui/icons-material/Download'
import { exporterRapportCsv, lireRapport } from '../api/imports.js'
import LignesRejetees from '../components/LignesRejetees.jsx'
import StatutImport from '../components/StatutImport.jsx'
import { formaterDate } from '../utils/format.js'

const COMPTEURS = [
  ['nb_lignes_lues', 'Lignes lues'],
  ['nb_lignes_chargees', 'Lignes chargées'],
  ['nb_lignes_rejetees', 'Lignes rejetées'],
  ['nb_lignes_corrigees', 'Lignes corrigées'],
  ['nb_doublons', 'Doublons supprimés'],
  ['nb_valeurs_manquantes', 'Valeurs manquantes traitées'],
]

function Controle({ rapport }) {
  const { controle } = rapport
  if (rapport.statut === 'EN_COURS')
    return <Alert severity="info">Import en cours : le rapport sera complet à la fin du traitement.</Alert>
  if (!controle.applicable)
    return (
      <Alert severity="error">
        Le chargement a échoué : aucune mesure de ce fichier n'a été enregistrée
        {controle.nb_lignes_non_chargees > 0 && ` (${controle.nb_lignes_non_chargees} lignes non chargées)`}.
      </Alert>
    )
  const detail = `${rapport.nb_lignes_lues} lues = ${rapport.nb_lignes_chargees} chargées + `
    + `${rapport.nb_lignes_rejetees} rejetées + ${rapport.nb_doublons} doublons`
  return controle.coherent
    ? <Alert severity="success">Contrôle OK : {detail}</Alert>
    : <Alert severity="warning">Contrôle incohérent : {rapport.nb_lignes_lues} lues, mais chargées + rejetées + doublons = {controle.chargees_rejetees_doublons}</Alert>
}

// Rapport de qualité d'un import (US-16 / SCRUM-33), ouvert depuis l'historique
export default function RapportImport() {
  const { idImport } = useParams()
  const [rapport, setRapport] = useState(null)
  const [erreur, setErreur] = useState('')
  const [erreurExport, setErreurExport] = useState('')
  const [export_, setExport] = useState(false)

  useEffect(() => {
    lireRapport(idImport).then(setRapport).catch((e) => setErreur(e.message))
  }, [idImport])

  const exporter = async () => {
    setExport(true)
    setErreurExport('')
    try {
      await exporterRapportCsv(idImport)
    } catch (e) {
      setErreurExport(e.message)
    } finally {
      setExport(false)
    }
  }

  const retour = (
    <Button component={RouterLink} to="/imports" startIcon={<ArrowBackIcon />} sx={{ alignSelf: 'flex-start' }}>
      Historique des imports
    </Button>
  )

  if (erreur) return <Stack spacing={2}>{retour}<Alert severity="error">{erreur}</Alert></Stack>
  if (!rapport) return <CircularProgress />

  return (
    <Stack spacing={2}>
      {retour}
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ justifyContent: 'space-between' }}>
        <Box>
          <Typography variant="h5" component="h1">Rapport de qualité</Typography>
          <Typography color="text.secondary">
            {rapport.nom_fichier} · importé le {formaterDate(rapport.date_import)} par {rapport.importe_par}
          </Typography>
        </Box>
        <Box>
          <Button variant="contained" startIcon={<DownloadIcon />} onClick={exporter} disabled={export_}>
            Exporter en CSV
          </Button>
        </Box>
      </Stack>
      {erreurExport && <Alert severity="error">{erreurExport}</Alert>}
      <Box><StatutImport statut={rapport.statut} libelle={rapport.libelle_statut} /></Box>
      <Controle rapport={rapport} />

      <Paper sx={{ maxWidth: 520 }}>
        <Table size="small" aria-label="Compteurs du rapport">
          <TableBody>
            {COMPTEURS.map(([cle, libelle]) => (
              <TableRow key={cle}>
                <TableCell component="th" scope="row">{libelle}</TableCell>
                <TableCell align="right" sx={{ fontWeight: 600 }}>{rapport[cle]}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Paper>

      {rapport.nb_lignes_rejetees > 0 && (
        <LignesRejetees idImport={idImport} total={rapport.nb_lignes_rejetees} />
      )}

      {rapport.colonnes_ignorees && (
        <Typography variant="body2">Colonnes ignorées : {rapport.colonnes_ignorees}</Typography>
      )}
      {rapport.message_erreur && <Alert severity="info">{rapport.message_erreur}</Alert>}
    </Stack>
  )
}
