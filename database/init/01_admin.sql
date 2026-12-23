-- NetAdvisor : rôles et comptes Oracle (exécuté par SYS dans FREEPDB1)
-- Arguments : &1 = mot de passe OWNER, &2 = mot de passe APP, &3 = mot de passe LECTURE
WHENEVER SQLERROR EXIT SQL.SQLCODE
-- N'affiche pas les commandes après remplacement de &1, &2, &3 (sinon les mots de passe sortent en clair)
SET VERIFY OFF
ALTER SESSION SET CONTAINER = FREEPDB1;

CREATE ROLE role_netadvisor_app;
CREATE ROLE role_netadvisor_lecture;

-- Propriétaire du schéma : crée les objets, ne sert pas à l'API
CREATE USER netadvisor_owner IDENTIFIED BY "&1" QUOTA UNLIMITED ON USERS;
GRANT CREATE SESSION, CREATE TABLE, CREATE SEQUENCE, CREATE PROCEDURE, CREATE TRIGGER TO netadvisor_owner;

-- Compte de l'API : droits limités par le rôle
CREATE USER netadvisor_app IDENTIFIED BY "&2";
GRANT CREATE SESSION TO netadvisor_app;
GRANT role_netadvisor_app TO netadvisor_app;

-- Compte lecture seule
CREATE USER netadvisor_lecture IDENTIFIED BY "&3";
GRANT CREATE SESSION TO netadvisor_lecture;
GRANT role_netadvisor_lecture TO netadvisor_lecture;
