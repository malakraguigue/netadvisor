import { AppBar, Box, Button, Container, Toolbar, Typography } from '@mui/material'
import { Navigate, NavLink, Route, Routes } from 'react-router-dom'
import Utilisateurs from './pages/Utilisateurs.jsx'

// Une entrée par page du menu : chaque US ajoute la sienne ici
const PAGES = [
  { chemin: '/utilisateurs', libelle: 'Utilisateurs', element: <Utilisateurs /> },
]

export default function App() {
  return (
    <>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="span" sx={{ mr: 4 }}>NetAdvisor</Typography>
          <Box component="nav" sx={{ display: 'flex', gap: 1 }}>
            {PAGES.map((page) => (
              <Button
                key={page.chemin} component={NavLink} to={page.chemin} color="inherit"
                sx={{ '&.active': { bgcolor: 'rgba(255,255,255,0.15)' } }}
              >
                {page.libelle}
              </Button>
            ))}
          </Box>
        </Toolbar>
      </AppBar>
      <Container sx={{ py: 3 }}>
        <Routes>
          {PAGES.map((page) => <Route key={page.chemin} path={page.chemin} element={page.element} />)}
          <Route path="*" element={<Navigate to={PAGES[0].chemin} replace />} />
        </Routes>
      </Container>
    </>
  )
}
