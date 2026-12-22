import { useEffect, useState } from 'react'
import { nombreAnomaliesActives } from '../api/anomalies'

// Nombre d'anomalies actives pour le badge du menu (US-26), relu à chaque changement de page.
// actif : faux pour un rôle sans accès aux anomalies (aucun appel à l'API).
// En cas d'erreur, le badge disparaît simplement (null).
export default function useNombreAnomalies(actif, pathname) {
  const [nombre, setNombre] = useState(null)

  useEffect(() => {
    if (!actif) return undefined
    let enCours = true
    nombreAnomaliesActives()
      .then((reponse) => enCours && setNombre(Number.isInteger(reponse?.nombre) ? reponse.nombre : null))
      .catch(() => enCours && setNombre(null))
    return () => {
      enCours = false
    }
  }, [actif, pathname])

  return actif ? nombre : null
}
