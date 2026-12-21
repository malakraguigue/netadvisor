import { requete } from './client.js'

// Anomalies classées par gravité (US-25) : { compteurs, anomalies, limite }
// gravite : CRITIQUE, MOYENNE ou FAIBLE (toutes si absente)
export const listerAnomalies = (gravite) =>
  requete(gravite ? `/anomalies?gravite=${encodeURIComponent(gravite)}` : '/anomalies')
