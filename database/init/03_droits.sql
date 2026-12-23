-- NetAdvisor : droits des rôles Oracle (les rôles et comptes sont créés dans 01_admin.sql)
ALTER SESSION SET CONTAINER = FREEPDB1;
ALTER SESSION SET CURRENT_SCHEMA = NETADVISOR_OWNER;

-- ------------------------------------------- droits : proposition à valider
-- Principe : trois comptes Oracle.
--   NETADVISOR_OWNER : propriétaire du schéma, utilisé seulement pour créer les objets.
--   NETADVISOR_APP   : compte de l'API, limité par le rôle ci-dessous.
--   NETADVISOR_LECTURE : lecture seule (requêtes du tableau de bord).
-- Les rôles analyste / responsable / admin sont appliqués par l'API (JWT) et
-- stockés dans la table ROLE.
-- Moindre privilège : l'application ne supprime jamais un utilisateur (on le désactive).

GRANT SELECT, INSERT, UPDATE         ON utilisateur            TO role_netadvisor_app;
GRANT SELECT                         ON role                   TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON jeton_reinitialisation TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON region                 TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON site                   TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON cellule                TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON import_fichier         TO role_netadvisor_app;
GRANT SELECT, INSERT                 ON rejet_ligne            TO role_netadvisor_app;
GRANT SELECT, INSERT, DELETE         ON stg_kpi                TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON mesure_kpi             TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON seuil                  TO role_netadvisor_app;
GRANT SELECT, UPDATE                 ON parametre_detection    TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON anomalie               TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON notification           TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON regle_recommandation   TO role_netadvisor_app;
GRANT SELECT, INSERT, UPDATE         ON recommandation         TO role_netadvisor_app;
GRANT SELECT, INSERT                 ON journal_audit          TO role_netadvisor_app;

GRANT SELECT ON region               TO role_netadvisor_lecture;
GRANT SELECT ON site                 TO role_netadvisor_lecture;
GRANT SELECT ON cellule              TO role_netadvisor_lecture;
GRANT SELECT ON mesure_kpi           TO role_netadvisor_lecture;
GRANT SELECT ON anomalie             TO role_netadvisor_lecture;
GRANT SELECT ON recommandation       TO role_netadvisor_lecture;
GRANT SELECT ON seuil                TO role_netadvisor_lecture;
GRANT SELECT ON regle_recommandation TO role_netadvisor_lecture;

