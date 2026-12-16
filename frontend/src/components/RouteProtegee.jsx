import { Navigate, Outlet } from 'react-router-dom'
import { lireSession } from '../session'

// Toute page placée sous cette route exige une session valide : sinon, retour à la connexion.
export default function RouteProtegee() {
  return lireSession() ? <Outlet /> : <Navigate to="/connexion" replace />
}
