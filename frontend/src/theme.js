import { createTheme } from '@mui/material/styles'

// Couleurs reprises du prototype NetAdvisor_Prototype.html
export const couleurs = {
  sidebar: '#0E2A47',
  primaire: '#2F6DB0',
  accent: '#3C7DC4',
  rose: '#C4707A',
  violet: '#8B6A9F',
}

// Thème MUI aligné sur les variables CSS de styles/netadvisor.css
export function creerTheme(mode) {
  const sombre = mode === 'dark'
  return createTheme({
    palette: {
      mode,
      primary: { main: couleurs.primaire, light: couleurs.accent, dark: couleurs.sidebar },
      secondary: { main: couleurs.rose },
      background: { default: sombre ? '#0A1626' : '#F5F7FB', paper: sombre ? '#10213A' : '#FFFFFF' },
      text: { primary: sombre ? '#E6EDF7' : '#14213D', secondary: sombre ? '#9DB0C8' : '#5A6478' },
    },
    shape: { borderRadius: 10 },
    typography: {
      fontFamily: '"Inter", system-ui, sans-serif',
      button: { textTransform: 'none', fontWeight: 600 },
    },
  })
}
