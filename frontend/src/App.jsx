import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import RouteProtegee from './components/RouteProtegee'
import AdministrationPage from './pages/AdministrationPage'
import AnomaliesPage from './pages/AnomaliesPage'
import HistoriqueImports from './pages/HistoriqueImports.jsx'
import ImportPage from './pages/ImportPage'
import LoginPage from './pages/LoginPage'
import RapportImport from './pages/RapportImport.jsx'
import RecommandationsPage from './pages/RecommandationsPage'
import TableauDeBordPage from './pages/TableauDeBordPage'
import Utilisateurs from './pages/Utilisateurs.jsx'

export default function App() {
  return (
    <Routes>
      <Route path="/connexion" element={<LoginPage />} />

      {/* Pages avec menu latéral : session obligatoire (US-01). Le contrôle par rôle viendra avec US-02. */}
      <Route element={<RouteProtegee />}>
      <Route element={<Layout />}>
        <Route path="/tableau-de-bord" element={<TableauDeBordPage />} />
        <Route path="/import" element={<ImportPage />} />
        <Route path="/imports" element={<HistoriqueImports />} />
        <Route path="/imports/:idImport/rapport" element={<RapportImport />} />
        <Route path="/anomalies" element={<AnomaliesPage />} />
        <Route path="/recommandations" element={<RecommandationsPage />} />
        <Route path="/administration" element={<AdministrationPage />} />
        <Route path="/utilisateurs" element={<Utilisateurs />} />
      </Route>
      </Route>

      <Route path="/" element={<Navigate to="/connexion" replace />} />
      <Route path="*" element={<Navigate to="/connexion" replace />} />
    </Routes>
  )
}
