-- NetAdvisor : procédures PL/SQL de l'ETL (exécuté par SYS dans FREEPDB1, après 02_schema.sql)
-- Peut être relancé sans risque (CREATE OR REPLACE) : c'est ainsi qu'on l'ajoute à une base déjà créée.
WHENEVER SQLERROR EXIT SQL.SQLCODE
ALTER SESSION SET CONTAINER = FREEPDB1;
ALTER SESSION SET CURRENT_SCHEMA = NETADVISOR_OWNER;

-- Fusionne les lignes d'un import, placées dans STG_KPI, dans le référentiel et dans MESURE_KPI :
--   1. ajoute les régions, sites et cellules inconnus (un élément déjà connu n'est pas modifié) ;
--   2. mesure déjà en base pour la même cellule et la même date (RG-ETL-13) :
--      - mêmes valeurs : ignorée, rien n'est modifié ;
--      - autres valeurs : l'ancienne et la nouvelle valeur sont écrites dans JOURNAL_AUDIT
--        (action MESURE_REMPLACEE, auteur = auteur de l'import), puis la mesure est remplacée ;
--      mesure nouvelle : insérée. Le MERGE sur (id_cellule, date_mesure) évite tout doublon ;
--   3. vide le staging de cet import.
-- Pas de COMMIT ni de gestion d'erreur ici : l'appelant (l'ETL en Python) garde la main sur la
-- transaction et fait un ROLLBACK complet en cas d'erreur (journal compris).
CREATE OR REPLACE PROCEDURE netadvisor_owner.fusionner_staging (p_id_import IN NUMBER) AS
    v_auteur netadvisor_owner.import_fichier.id_utilisateur%TYPE;
BEGIN
    SELECT id_utilisateur INTO v_auteur
    FROM netadvisor_owner.import_fichier
    WHERE id_import = p_id_import;

    MERGE INTO netadvisor_owner.region r
    USING (SELECT DISTINCT nom_region FROM netadvisor_owner.stg_kpi WHERE id_import = p_id_import) s
    ON (r.nom = s.nom_region)
    WHEN NOT MATCHED THEN INSERT (nom) VALUES (s.nom_region);

    MERGE INTO netadvisor_owner.site t
    USING (
        SELECT s.code_site, MIN(r.id_region) AS id_region
        FROM netadvisor_owner.stg_kpi s
        JOIN netadvisor_owner.region r ON r.nom = s.nom_region
        WHERE s.id_import = p_id_import
        GROUP BY s.code_site
    ) s
    ON (t.code_site = s.code_site)
    WHEN NOT MATCHED THEN INSERT (code_site, id_region) VALUES (s.code_site, s.id_region);

    MERGE INTO netadvisor_owner.cellule c
    USING (
        SELECT s.code_cellule, MIN(t.id_site) AS id_site
        FROM netadvisor_owner.stg_kpi s
        JOIN netadvisor_owner.site t ON t.code_site = s.code_site
        WHERE s.id_import = p_id_import
        GROUP BY s.code_cellule
    ) s
    ON (c.code_cellule = s.code_cellule)
    WHEN NOT MATCHED THEN INSERT (code_cellule, id_site) VALUES (s.code_cellule, s.id_site);

    -- Trace des mesures qui vont être remplacées, avant le MERGE (pour garder l'ancienne valeur).
    -- DECODE(a, b, 0, 1) vaut 1 quand a et b diffèrent, en comptant deux valeurs vides comme égales.
    INSERT INTO netadvisor_owner.journal_audit
        (id_utilisateur, action, table_concernee, id_ligne, ancienne_valeur, nouvelle_valeur)
    SELECT v_auteur, 'MESURE_REMPLACEE', 'MESURE_KPI', m.id_mesure,
           JSON_OBJECT('id_import' VALUE m.id_import, 'trafic_go' VALUE m.trafic_go,
                       'taux_coupure_pct' VALUE m.taux_coupure_pct, 'debit_mbps' VALUE m.debit_mbps,
                       'latence_ms' VALUE m.latence_ms, 'disponibilite_pct' VALUE m.disponibilite_pct
                       ABSENT ON NULL),
           JSON_OBJECT('id_import' VALUE p_id_import, 'trafic_go' VALUE s.trafic_go,
                       'taux_coupure_pct' VALUE s.taux_coupure_pct, 'debit_mbps' VALUE s.debit_mbps,
                       'latence_ms' VALUE s.latence_ms, 'disponibilite_pct' VALUE s.disponibilite_pct
                       ABSENT ON NULL)
    FROM netadvisor_owner.stg_kpi s
    JOIN netadvisor_owner.cellule c ON c.code_cellule = s.code_cellule
    JOIN netadvisor_owner.mesure_kpi m ON m.id_cellule = c.id_cellule AND m.date_mesure = s.date_mesure
    WHERE s.id_import = p_id_import
      AND (   DECODE(m.trafic_go,         s.trafic_go,         0, 1) = 1
           OR DECODE(m.taux_coupure_pct,  s.taux_coupure_pct,  0, 1) = 1
           OR DECODE(m.debit_mbps,        s.debit_mbps,        0, 1) = 1
           OR DECODE(m.latence_ms,        s.latence_ms,        0, 1) = 1
           OR DECODE(m.disponibilite_pct, s.disponibilite_pct, 0, 1) = 1);

    MERGE INTO netadvisor_owner.mesure_kpi m
    USING (
        SELECT c.id_cellule, s.date_mesure, s.trafic_go, s.taux_coupure_pct,
               s.debit_mbps, s.latence_ms, s.disponibilite_pct, s.score_qos
        FROM netadvisor_owner.stg_kpi s
        JOIN netadvisor_owner.cellule c ON c.code_cellule = s.code_cellule
        WHERE s.id_import = p_id_import
    ) s
    ON (m.id_cellule = s.id_cellule AND m.date_mesure = s.date_mesure)
    WHEN MATCHED THEN UPDATE SET
        m.id_import         = p_id_import,
        m.trafic_go         = s.trafic_go,
        m.taux_coupure_pct  = s.taux_coupure_pct,
        m.debit_mbps        = s.debit_mbps,
        m.latence_ms        = s.latence_ms,
        m.disponibilite_pct = s.disponibilite_pct,
        m.score_qos         = s.score_qos
    WHERE  DECODE(m.trafic_go,         s.trafic_go,         0, 1) = 1
        OR DECODE(m.taux_coupure_pct,  s.taux_coupure_pct,  0, 1) = 1
        OR DECODE(m.debit_mbps,        s.debit_mbps,        0, 1) = 1
        OR DECODE(m.latence_ms,        s.latence_ms,        0, 1) = 1
        OR DECODE(m.disponibilite_pct, s.disponibilite_pct, 0, 1) = 1
    WHEN NOT MATCHED THEN INSERT
        (id_cellule, id_import, date_mesure, trafic_go, taux_coupure_pct, debit_mbps, latence_ms,
         disponibilite_pct, score_qos)
    VALUES
        (s.id_cellule, p_id_import, s.date_mesure, s.trafic_go, s.taux_coupure_pct, s.debit_mbps,
         s.latence_ms, s.disponibilite_pct, s.score_qos);

    DELETE FROM netadvisor_owner.stg_kpi WHERE id_import = p_id_import;
END fusionner_staging;
/
SHOW ERRORS PROCEDURE netadvisor_owner.fusionner_staging

-- Le droit est donné ici, et pas dans 03_droits.sql, car 03_droits.sql s'exécute avant la création
-- de la procédure. Grâce aux droits du propriétaire (AUTHID DEFINER par défaut), le compte de l'API
-- n'a besoin que de EXECUTE pour que la procédure écrive dans les tables.
GRANT EXECUTE ON netadvisor_owner.fusionner_staging TO role_netadvisor_app;
