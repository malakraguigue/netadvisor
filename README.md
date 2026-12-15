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
- Git et Docker Desktop (pour Oracle)

### 1. Variables d'environnement
Copier le modèle puis choisir ses propres mots de passe (le fichier `.env` n'est jamais versionné) :

```bash
cp .env.example .env
```

Si le port 1521 est déjà utilisé sur le PC, mettre `ORACLE_PORT=1522` dans `.env`.

### 2. Base Oracle (Docker)

1. Démarrer : `docker compose up -d`
2. Attendre la ligne `DATABASE IS READY TO USE!` : `docker logs -f netadvisor-oracle`
   (premier démarrage : plusieurs minutes).
3. Créer les comptes, les tables et les données de départ, une seule fois :
   `docker exec netadvisor-oracle bash /opt/oracle/scripts/setup/00_init.sh`
4. Vérifier : `docker exec -it netadvisor-oracle sqlplus / as sysdba`, puis
   `ALTER SESSION SET CONTAINER = FREEPDB1;` et `SELECT code FROM netadvisor_owner.role;`
   (doit afficher ADMIN, ANALYSTE, RESPONSABLE).

Repartir de zéro : `docker compose down -v`, puis reprendre à l'étape 1.

Comptes Oracle : NETADVISOR_OWNER (crée le schéma), NETADVISOR_APP (utilisé par l'API,
sans droit de suppression sur les utilisateurs), NETADVISOR_LECTURE (lecture seule).
Compte administrateur de l'application, pour le développement uniquement :
identifiant `admin`, mot de passe `ChangeMe!2026` (à changer).

### 3. Back-end (FastAPI)

Depuis `backend/` (sous Windows, utiliser Git Bash) :

```bash
python -m venv .venv
source .venv/Scripts/activate        # macOS / Linux : source .venv/bin/activate
pip install -r requirements-dev.txt
set -a; source ../.env; set +a        # charge les variables de .env
NETADVISOR_AUTH_DEV=1 uvicorn app.main:app --reload
```

- API : http://localhost:8000 ; documentation interactive : http://localhost:8000/docs
- Santé : http://localhost:8000/health renvoie `{"api": "ok", "base": "ok"}` quand Oracle répond,
  `"base": "indisponible"` sinon.
- Tests (sans base) : `pytest` ; qualité : `ruff check .`

`NETADVISOR_AUTH_DEV=1` : en attendant la connexion par JWT (US-01), l'appelant est considéré comme
l'administrateur de départ. Sans cette variable, les routes protégées répondent 401.
Ne jamais l'activer ailleurs que sur son poste.

### 4. Front-end (React + MUI)

Depuis `frontend/`, avec l'API lancée sur le port 8000 :

```bash
npm ci
npm run dev    # http://localhost:5173 (les appels /api sont redirigés vers l'API)
```

- Toujours installer avec `npm ci` (versions exactes du `package-lock.json`). Pour ajouter une
  dépendance, en parler à l'équipe puis committer `package.json` et `package-lock.json` ensemble.
- Tests, lint et build : `npm test`, `npm run lint`, `npm run build`

## Collaboration
Voir CONTRIBUTING.md.
