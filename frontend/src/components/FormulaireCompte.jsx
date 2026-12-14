import { useState } from 'react'
import {
  Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, IconButton, InputAdornment,
  List, ListItem, ListItemIcon, ListItemText, MenuItem, Stack, TextField,
} from '@mui/material'
import CheckCircleIcon from '@mui/icons-material/CheckCircle'
import RadioButtonUncheckedIcon from '@mui/icons-material/RadioButtonUnchecked'
import Visibility from '@mui/icons-material/Visibility'
import VisibilityOff from '@mui/icons-material/VisibilityOff'
import { creerUtilisateur } from '../api/utilisateurs.js'
import { motDePasseValide, reglesMotDePasse } from '../utils/motDePasse.js'

export const ROLES = [
  { code: 'ANALYSTE', libelle: 'Analyste réseau' },
  { code: 'RESPONSABLE', libelle: 'Responsable technique' },
  { code: 'ADMIN', libelle: 'Administrateur' },
]

const VIDE = { nom_complet: '', nom_utilisateur: '', mot_de_passe: '', role: 'ANALYSTE' }
const FORMAT_IDENTIFIANT = /^[A-Za-z0-9._-]{3,50}$/

function verifier(valeurs) {
  const erreurs = {}
  if (!valeurs.nom_complet.trim()) erreurs.nom_complet = 'Le nom est obligatoire.'
  if (!FORMAT_IDENTIFIANT.test(valeurs.nom_utilisateur.trim()))
    erreurs.nom_utilisateur = '3 à 50 caractères : lettres sans accent, chiffres, « . », « - » ou « _ ».'
  if (!motDePasseValide(valeurs.mot_de_passe))
    erreurs.mot_de_passe = 'Le mot de passe ne respecte pas les règles ci-dessous.'
  return erreurs
}

// Fenêtre de création d'un compte, réservée à l'administrateur (US-03 / SCRUM-32)
export default function FormulaireCompte({ ouvert, onFermer, onCree }) {
  const [valeurs, setValeurs] = useState(VIDE)
  const [erreurs, setErreurs] = useState({})
  const [erreurGenerale, setErreurGenerale] = useState('')
  const [envoi, setEnvoi] = useState(false)
  const [voirMotDePasse, setVoirMotDePasse] = useState(false)

  const changer = (champ) => (evenement) => {
    setValeurs({ ...valeurs, [champ]: evenement.target.value })
    setErreurs({ ...erreurs, [champ]: undefined })
  }

  const fermer = () => {
    setValeurs(VIDE)
    setErreurs({})
    setErreurGenerale('')
    onFermer()
  }

  const envoyer = async (evenement) => {
    evenement.preventDefault()
    setErreurGenerale('')
    const trouvees = verifier(valeurs)
    setErreurs(trouvees)
    if (Object.keys(trouvees).length) return

    setEnvoi(true)
    try {
      const compte = await creerUtilisateur({
        ...valeurs,
        nom_complet: valeurs.nom_complet.trim(),
        nom_utilisateur: valeurs.nom_utilisateur.trim(),
      })
      setValeurs(VIDE)
      onCree(compte)
    } catch (erreur) {
      if (erreur.statut === 409) setErreurs({ nom_utilisateur: erreur.message })
      else if (Object.keys(erreur.champs || {}).length) setErreurs(erreur.champs)
      else setErreurGenerale(erreur.message)
    } finally {
      setEnvoi(false)
    }
  }

  return (
    <Dialog open={ouvert} onClose={fermer} fullWidth maxWidth="sm">
      <Box component="form" onSubmit={envoyer} noValidate>
        <DialogTitle>Créer un compte</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {erreurGenerale && <Alert severity="error">{erreurGenerale}</Alert>}
            <TextField
              label="Nom complet" value={valeurs.nom_complet} onChange={changer('nom_complet')}
              error={!!erreurs.nom_complet} helperText={erreurs.nom_complet} required autoFocus
              slotProps={{ htmlInput: { maxLength: 100 } }}
            />
            <TextField
              label="Identifiant" value={valeurs.nom_utilisateur} onChange={changer('nom_utilisateur')}
              error={!!erreurs.nom_utilisateur} helperText={erreurs.nom_utilisateur} required
              autoComplete="off" slotProps={{ htmlInput: { maxLength: 50 } }}
            />
            <TextField
              label="Mot de passe initial" value={valeurs.mot_de_passe} onChange={changer('mot_de_passe')}
              type={voirMotDePasse ? 'text' : 'password'} autoComplete="new-password" required
              error={!!erreurs.mot_de_passe} helperText={erreurs.mot_de_passe}
              slotProps={{
                input: {
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton
                        aria-label={voirMotDePasse ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                        onClick={() => setVoirMotDePasse(!voirMotDePasse)} edge="end"
                      >
                        {voirMotDePasse ? <VisibilityOff /> : <Visibility />}
                      </IconButton>
                    </InputAdornment>
                  ),
                },
              }}
            />
            <List dense disablePadding aria-label="Règles du mot de passe">
              {reglesMotDePasse(valeurs.mot_de_passe).map((regle) => (
                <ListItem key={regle.libelle} disableGutters sx={{ py: 0 }}>
                  <ListItemIcon sx={{ minWidth: 30 }}>
                    {regle.ok
                      ? <CheckCircleIcon fontSize="small" color="success" />
                      : <RadioButtonUncheckedIcon fontSize="small" color="disabled" />}
                  </ListItemIcon>
                  <ListItemText primary={regle.libelle} />
                </ListItem>
              ))}
            </List>
            <TextField
              select label="Rôle" value={valeurs.role} onChange={changer('role')}
              error={!!erreurs.role} helperText={erreurs.role}
            >
              {ROLES.map((role) => (
                <MenuItem key={role.code} value={role.code}>{role.libelle}</MenuItem>
              ))}
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={fermer}>Annuler</Button>
          <Button type="submit" variant="contained" disabled={envoi}>
            {envoi ? 'Création…' : 'Créer le compte'}
          </Button>
        </DialogActions>
      </Box>
    </Dialog>
  )
}
