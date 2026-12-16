import { useEffect, useState } from 'react'
import {
  Alert, Button, Chip, CircularProgress, Paper, Snackbar, Stack, Table, TableBody, TableCell,
  TableContainer, TableHead, TableRow, Typography,
} from '@mui/material'
import PersonAddIcon from '@mui/icons-material/PersonAdd'
import { listerUtilisateurs } from '../api/utilisateurs.js'
import FormulaireCompte from '../components/FormulaireCompte.jsx'
import { formaterDate } from '../utils/format.js'
import { libelleRole } from '../utils/roles.js'

// Gestion des comptes (administrateur) : liste et création
export default function Utilisateurs() {
  const [comptes, setComptes] = useState([])
  const [chargement, setChargement] = useState(true)
  const [erreur, setErreur] = useState('')
  const [formulaireOuvert, setFormulaireOuvert] = useState(false)
  const [confirmation, setConfirmation] = useState('')

  // Incrémenté après une création : relance le chargement de la liste
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let actif = true // ignore une réponse arrivée après la fermeture de la page
    listerUtilisateurs()
      .then((liste) => {
        if (actif) {
          setComptes(liste)
          setErreur('')
        }
      })
      .catch((e) => actif && setErreur(e.message))
      .finally(() => actif && setChargement(false))
    return () => {
      actif = false
    }
  }, [version])

  const apresCreation = (compte) => {
    setFormulaireOuvert(false)
    setConfirmation(`Le compte « ${compte.nom_utilisateur} » a été créé.`)
    setVersion((v) => v + 1)
  }

  return (
    <Stack spacing={2}>
      <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center' }}>
        <Typography variant="h5" component="h1">Utilisateurs</Typography>
        <Button variant="contained" startIcon={<PersonAddIcon />} onClick={() => setFormulaireOuvert(true)}>
          Créer un compte
        </Button>
      </Stack>

      {erreur && <Alert severity="error">{erreur}</Alert>}

      <TableContainer component={Paper}>
        <Table size="small" aria-label="Liste des comptes">
          <TableHead>
            <TableRow>
              <TableCell>Nom</TableCell>
              <TableCell>Identifiant</TableCell>
              <TableCell>Rôle</TableCell>
              <TableCell>État</TableCell>
              <TableCell>Créé le</TableCell>
              <TableCell>Dernière connexion</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {chargement && (
              <TableRow><TableCell colSpan={6} align="center"><CircularProgress size={24} /></TableCell></TableRow>
            )}
            {!chargement && comptes.map((compte) => (
              <TableRow key={compte.id_utilisateur}>
                <TableCell>{compte.nom_complet}</TableCell>
                <TableCell>{compte.nom_utilisateur}</TableCell>
                <TableCell>{libelleRole(compte.role)}</TableCell>
                <TableCell>
                  <Chip size="small" label={compte.actif ? 'Actif' : 'Désactivé'} color={compte.actif ? 'success' : 'default'} />
                </TableCell>
                <TableCell>{formaterDate(compte.date_creation)}</TableCell>
                <TableCell>{formaterDate(compte.derniere_connexion)}</TableCell>
              </TableRow>
            ))}
            {!chargement && !erreur && comptes.length === 0 && (
              <TableRow><TableCell colSpan={6} align="center">Aucun compte.</TableCell></TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <FormulaireCompte ouvert={formulaireOuvert} onFermer={() => setFormulaireOuvert(false)} onCree={apresCreation} />
      <Snackbar
        open={!!confirmation} autoHideDuration={4000} onClose={() => setConfirmation('')}
        message={confirmation} anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      />
    </Stack>
  )
}
