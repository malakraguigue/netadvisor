import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import AdministrationPage from './pages/AdministrationPage'
import AnomaliesPage from './pages/AnomaliesPage'
import ImportPage from './pages/ImportPage'
import LoginPage from './pages/LoginPage'
import RecommandationsPage from './pages/RecommandationsPage'
import TableauDeBordPage from './pages/TableauDeBordPage'

export default function App() {
  return (
    <Routes>
      <Route path="/connexion" element={<LoginPage />} />

      {/* Pages avec menu latéral. La protection par jeton et par rôle viendra avec US-01 / US-02. */}
      <Route element={<Layout />}>
        <Route path="/tableau-de-bord" element={<TableauDeBordPage />} />
        <Route path="/import" element={<ImportPage />} />
        <Route path="/anomalies" element={<AnomaliesPage />} />
        <Route path="/recommandations" element={<RecommandationsPage />} />
        <Route path="/administration" element={<AdministrationPage />} />
      </Route>

      <Route path="/" element={<Navigate to="/connexion" replace />} />
      <Route path="*" element={<Navigate to="/connexion" replace />} />
    </Routes>
  )
}
