import { useMemo, useState } from 'react'
import CssBaseline from '@mui/material/CssBaseline'
import { ThemeProvider } from '@mui/material/styles'
import { CLE_MODE, ModeContext } from './modeContext'
import { creerTheme } from '../theme'

// Garde le mode clair/sombre (mémorisé dans le navigateur) et pose la classe
// .light ou .dark qui active les variables CSS du prototype.
export default function ModeProvider({ children }) {
  const [mode, setMode] = useState(() => (localStorage.getItem(CLE_MODE) === 'dark' ? 'dark' : 'light'))

  const valeur = useMemo(
    () => ({
      mode,
      basculer: () =>
        setMode((m) => {
          const suivant = m === 'dark' ? 'light' : 'dark'
          localStorage.setItem(CLE_MODE, suivant)
          return suivant
        }),
    }),
    [mode],
  )
  const theme = useMemo(() => creerTheme(mode), [mode])

  return (
    <ModeContext.Provider value={valeur}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <div className={mode}>{children}</div>
      </ThemeProvider>
    </ModeContext.Provider>
  )
}
