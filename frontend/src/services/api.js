import axios from 'axios'

export const CLE_JETON = 'netadvisor_jeton'

// URL de l'API lue dans frontend/.env (VITE_API_URL), jamais écrite en dur
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
})

// Ajoute le jeton JWT à chaque requête s'il existe (utilisé à partir de US-01)
api.interceptors.request.use((config) => {
  const jeton = localStorage.getItem(CLE_JETON)
  if (jeton) {
    config.headers.Authorization = `Bearer ${jeton}`
  }
  return config
})

export default api
