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
À compléter au fil du Sprint 1 (Oracle avec Docker, back-end, front-end).

## Collaboration
Voir CONTRIBUTING.md.

## Lancer la base Oracle (Docker)

1. Copier `.env.example` en `.env` et choisir les mots de passe (ne jamais committer `.env`).
   Si le port 1521 est déjà utilisé sur le PC, ajouter `ORACLE_PORT=1522` dans `.env`.
2. Démarrer : `docker compose up -d`
3. Attendre la ligne `DATABASE IS READY TO USE!` : `docker logs -f netadvisor-oracle`
   (premier démarrage : plusieurs minutes).
4. Créer les comptes, les tables et les données de départ, une seule fois :
   `docker exec netadvisor-oracle bash /opt/oracle/scripts/setup/00_init.sh`
5. Vérifier : `docker exec -it netadvisor-oracle sqlplus / as sysdba`, puis
   `ALTER SESSION SET CONTAINER = FREEPDB1;` et `SELECT code FROM netadvisor_owner.role;`
   (doit afficher ADMIN, ANALYSTE, RESPONSABLE).

Repartir de zéro : `docker compose down -v`, puis reprendre à l'étape 2.

Comptes Oracle : NETADVISOR_OWNER (crée le schéma), NETADVISOR_APP (utilisé par l'API,
sans droit de suppression sur les utilisateurs), NETADVISOR_LECTURE (lecture seule).
Compte administrateur de l'application, pour le développement uniquement :
identifiant `admin`, mot de passe `ChangeMe!2026` (à changer).
