# NetAdvisor

Plateforme d'analyse de données télécom : import de fichiers CSV de KPI réseau, traitement ETL, chargement dans Oracle, détection d'anomalies et recommandations.

Projet Agile, Génie Informatique, ENSA Tanger. Encadrant : Pr. Hassan BADIR.

## Équipe
- Malak Raguigue : coordination du projet et développement (gestion des comptes, rapport de qualité)
- Aya El Jebari : base de données Oracle et traitement des données (ETL)
- Aya Diaz : développement back-end et front-end (connexion, rôles, import des fichiers)
- Fatine Bendiher : qualité, tests et intégration continue
- Dounia Khayar : analyse fonctionnelle et règles métier

## Structure du dépôt
- backend/ : API FastAPI (auth, ETL, anomalies, recommandations)
- frontend/ : application React avec MUI
- database/ : scripts Oracle (schéma, comptes, données de départ) et docker-compose
- data/ : fichiers CSV de test
- docs/ : documentation du projet

## Fonctionnalités

Planning : Sprint 1 du 10 au 16 décembre 2026, Sprint 2 du 17 au 23 décembre, finalisation du 24 au 26 décembre.

| Module | Description | Sprint | État |
| --- | --- | --- | --- |
| M1 : Authentification | Connexion, rôles (analyste, responsable, administrateur), gestion des comptes | 1 | 🟡 En cours |
| M2 : Import / export | Import CSV avec vérification du format, historique des imports, export CSV | 1 et 2 | 🟡 En cours |
| M3 : ETL | Nettoyage, normalisation, chargement, rapport de qualité | 1 | 🟡 En cours |
| M4 : Tableau de bord | KPI, filtres (période, région, site, cellule), évolution, classement des cellules | 2 | ⬜ À faire |
| M5 : Anomalies | Seuils configurables, écart à l'historique, gravité | 2 | ⬜ À faire |
| M6 : Recommandations | Cause probable, action proposée, suivi du statut | 2 | ⬜ À faire |
| Bonus : IA | Détection d'anomalies par apprentissage automatique | Finalisation | ⬜ Si le temps le permet |

<!-- Mettre à jour la colonne État à chaque fin de sprint : ⬜ À faire, 🟡 En cours, ✅ Terminé -->

## Fonctionnement général

La donnée suit un chemin unique, du fichier importé jusqu'à la recommandation :

1. Import du fichier CSV, avec vérification du format.
2. ETL : nettoyage, normalisation et rapport de qualité.
3. Chargement dans la base Oracle.
4. Analyse et tableau de bord.
5. Détection des anomalies.
6. Recommandations d'action.

## Données de test

Le projet n'utilise pas de données réelles d'opérateur. Les données sont synthétiques, calées sur des valeurs publiées pour les réseaux mobiles marocains (débit, latence) et sur des seuils courants (taux de coupure, disponibilité).

Format attendu : UTF-8, séparateur `;`, point décimal, dates `AAAA-MM-JJ`, 9 colonnes :

| Colonne | Unité |
| --- | --- |
| `date` | AAAA-MM-JJ |
| `cellule`, `site`, `region` | texte |
| `trafic` | Go par jour |
| `taux_coupure` | % |
| `debit` | Mbit/s |
| `latence` | ms |
| `disponibilite` | % |

Les fichiers sont dans `data/NetAdvisor_scenarios_test/` :

| Fichier | Contenu |
| --- | --- |
| `01_…csv` à `21_…csv` | Scénarios de test numérotés : import, ETL, anomalies, tableau de bord, performance |
| `GUIDE_SCENARIOS.md` | Résultat attendu de chaque scénario, avec les règles de gestion appliquées |
| `resultats_attendus.json` | Résultats attendus, pour les tests automatiques |
| `verifier_scenarios.py` | Recalcule les résultats attendus à partir des CSV et les compare à `resultats_attendus.json` |
| `generer_scenarios.py` | Régénère tous les fichiers ; l'option `--gros-fichier` crée le fichier 22 (plus de 20 Mo, non versionné) |
| `exemple_kpi_reseau.csv` | 52 lignes avec des erreurs et anomalies connues, pour les tests rapides (détail dans `erreurs_et_anomalies.txt`) |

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

Remplir aussi `JWT_SECRET` (obligatoire pour se connecter), avec une valeur générée par :
`python -c "import secrets; print(secrets.token_hex(32))"`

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
uvicorn app.main:app --reload
```

- API : http://localhost:8000 ; documentation interactive : http://localhost:8000/docs
- Santé : http://localhost:8000/health renvoie `{"api": "ok", "base": "ok"}` quand Oracle répond,
  `"base": "indisponible"` sinon.
- Tests (sans base) : `pytest` ; qualité : `ruff check .`

Connexion (US-01) : `POST /auth/login` avec `{"nom_utilisateur", "mot_de_passe"}` renvoie un jeton JWT.
Les autres routes exigent l'en-tête `Authorization: Bearer <jeton>` (sinon 401). Dans
http://localhost:8000/docs, se connecter avec `/auth/login`, copier le jeton puis cliquer sur « Authorize ».
La session expire après 30 minutes sans activité (`JWT_EXPIRE_MINUTES`).

### 4. Front-end (React + MUI)

Depuis `frontend/`, avec l'API lancée sur le port 8000 :

```bash
npm ci
npm run dev    # http://localhost:5173 (les appels /api sont redirigés vers l'API)
```

Se connecter avec le compte administrateur de départ (voir la section Oracle), puis créer les autres
comptes depuis Administration.

- Toujours installer avec `npm ci` (versions exactes du `package-lock.json`). Pour ajouter une
  dépendance, en parler à l'équipe puis committer `package.json` et `package-lock.json` ensemble.
- Tests, lint et build : `npm test`, `npm run lint`, `npm run build`

## Tests

Le plan de tests décrit les modules à tester, les types de tests, tous les cas de test et le workflow d'un test.

Pour écrire un test :

1. Partir d'un cas de test du plan (ex. `CT-M3-01`) et de son fichier de scénario.
2. Nommer le test avec l'identifiant du cas : `test_CT_M3_01_rapport_qualite`.
3. Lire le résultat attendu dans `resultats_attendus.json`, sans l'écrire en dur dans le test.

## Documentation

| Document | Contenu |
| --- | --- |
| Cahier des charges | Contexte, besoins, périmètre, planning |
| Definition of Done | Critères pour qu'une tâche soit terminée |
| Plan de tests | Modules, types de tests, cas de test, workflow, suivi des bugs |
| Guide des scénarios | Résultat attendu de chaque fichier de test |

## Collaboration
Voir CONTRIBUTING.md.
