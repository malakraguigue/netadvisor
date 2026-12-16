import { createContext, useContext } from 'react'

export const CLE_MODE = 'netadvisor_mode'

export const ModeContext = createContext({ mode: 'light', basculer: () => {} })

// Mode d'affichage courant : 'light' ou 'dark'
export const useMode = () => useContext(ModeContext)
