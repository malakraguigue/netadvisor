# NetAdvisor

Plateforme d'analyse de données télécom : import de fichiers CSV de KPI réseau, traitement ETL, chargement dans Oracle, détection d'anomalies et recommandations.

Projet Agile, Génie Informatique, ENSA Tanger. Encadrant : Pr. Hassan BADIR.

## Équipe
- Malak Raguigue : coordination
- Dounia Khayar : analyse
- Aya El Jebari : conception et développement
- Aya Diaz : conception et développement
- Fatine Bendiher : qualité et documentation

## Structure du dépôt
- backend/ : API FastAPI (auth, ETL, anomalies, recommandations)
- frontend/ : application React avec MUI
- database/ : scripts Oracle (schéma, comptes, données de départ) et docker-compose
- data/ : fichiers CSV de test
- docs/ : documentation du projet

## Installation

### Prérequis
- Python 3.14 (voir `.python-version`)
- Node.js 26 (voir `.nvmrc`)
- Git ; Docker Desktop pour Oracle (procédure ajoutée avec SCRUM-23)

### 1. Variables d'environnement
Copier les modèles puis remplir les valeurs (les fichiers `.env` ne sont jamais versionnés) :

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
```

### 2. Back-end (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate     macOS / Linux : source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

- API : http://localhost:8000
- Documentation interactive : http://localhost:8000/docs
- Santé : http://localhost:8000/health renvoie `{"api": "ok", "base": "ok"}` quand Oracle est lancé, `"base": "indisponible"` sinon.

Tests et qualité : `pytest` et `ruff check .`

### 3. Front-end (React + MUI)

```bash
cd frontend
npm ci
npm run dev
```

- Application : http://localhost:5173 (page de connexion)
- Toujours installer avec `npm ci` (versions exactes du `package-lock.json`). Pour ajouter une dépendance, en parler à l'équipe puis committer `package.json` et `package-lock.json` ensemble.

Tests, lint et build : `npm test`, `npm run lint`, `npm run build`

## Collaboration
Voir CONTRIBUTING.md.
