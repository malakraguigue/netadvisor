#!/bin/bash
# Exécuté une seule fois par l'image Oracle, à la première création de la base.
# Les mots de passe viennent des variables d'environnement (fichier .env), jamais du code.
set -e
cd /opt/oracle/scripts/setup
sqlplus -s / as sysdba @01_admin.sql "$NETADVISOR_OWNER_PASSWORD" "$NETADVISOR_APP_PASSWORD" "$NETADVISOR_LECTURE_PASSWORD"
sqlplus -s / as sysdba @02_schema.sql
sqlplus -s / as sysdba @03_droits.sql
sqlplus -s / as sysdba @04_donnees_depart.sql
sqlplus -s / as sysdba @05_procedures.sql
