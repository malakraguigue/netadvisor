-- NetAdvisor : création des tables (exécuté dans le schéma NETADVISOR_OWNER, base FREEPDB1)
ALTER SESSION SET CONTAINER = FREEPDB1;
ALTER SESSION SET CURRENT_SCHEMA = NETADVISOR_OWNER;

-- ---------------------------------------------------------------- comptes
CREATE TABLE role (
    id_role   NUMBER GENERATED ALWAYS AS IDENTITY,
    code      VARCHAR2(20)  NOT NULL,
    libelle   VARCHAR2(60)  NOT NULL,
    CONSTRAINT pk_role PRIMARY KEY (id_role),
    CONSTRAINT uk_role_code UNIQUE (code),
    CONSTRAINT ck_role_code CHECK (code IN ('ANALYSTE', 'RESPONSABLE', 'ADMIN'))
);

CREATE TABLE utilisateur (
    id_utilisateur     NUMBER GENERATED ALWAYS AS IDENTITY,
    nom_utilisateur    VARCHAR2(50)  NOT NULL,
    mot_de_passe_hash  VARCHAR2(100) NOT NULL,
    nom_complet        VARCHAR2(100) NOT NULL,
    actif              NUMBER(1)     DEFAULT 1 NOT NULL,
    date_creation      TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    derniere_connexion TIMESTAMP,
    nb_echecs          NUMBER        DEFAULT 0 NOT NULL,  -- échecs de connexion consécutifs
    verrouille_jusqua  TIMESTAMP,                         -- compte bloqué jusqu'à cette date
    mot_de_passe_a_changer NUMBER(1) DEFAULT 1 NOT NULL,  -- 1 : changement obligatoire à la connexion
    id_role            NUMBER        NOT NULL,
    CONSTRAINT pk_utilisateur PRIMARY KEY (id_utilisateur),
    CONSTRAINT uk_utilisateur_nom UNIQUE (nom_utilisateur),
    CONSTRAINT ck_utilisateur_actif CHECK (actif IN (0, 1)),
    CONSTRAINT ck_utilisateur_nb_echecs CHECK (nb_echecs >= 0),
    CONSTRAINT ck_utilisateur_mdp_a_changer CHECK (mot_de_passe_a_changer IN (0, 1)),
    CONSTRAINT fk_utilisateur_role FOREIGN KEY (id_role) REFERENCES role (id_role)
);

-- Mot de passe oublié : on stocke l'empreinte du jeton (jamais le jeton lui-même).
CREATE TABLE jeton_reinitialisation (
    id_jeton         NUMBER GENERATED ALWAYS AS IDENTITY,
    id_utilisateur   NUMBER        NOT NULL,
    jeton_hash       VARCHAR2(100) NOT NULL,
    date_creation    TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    date_expiration  TIMESTAMP     NOT NULL,
    utilise          NUMBER(1)     DEFAULT 0 NOT NULL,
    CONSTRAINT pk_jeton_reinitialisation PRIMARY KEY (id_jeton),
    CONSTRAINT uk_jeton_hash UNIQUE (jeton_hash),
    CONSTRAINT ck_jeton_utilise CHECK (utilise IN (0, 1)),
    CONSTRAINT fk_jeton_utilisateur FOREIGN KEY (id_utilisateur) REFERENCES utilisateur (id_utilisateur)
);

-- ------------------------------------------------------- référentiel réseau
CREATE TABLE region (
    id_region  NUMBER GENERATED ALWAYS AS IDENTITY,
    nom        VARCHAR2(60) NOT NULL,
    CONSTRAINT pk_region PRIMARY KEY (id_region),
    CONSTRAINT uk_region_nom UNIQUE (nom)
);

CREATE TABLE site (
    id_site    NUMBER GENERATED ALWAYS AS IDENTITY,
    code_site  VARCHAR2(30)  NOT NULL,
    nom        VARCHAR2(100),
    id_region  NUMBER        NOT NULL,
    CONSTRAINT pk_site PRIMARY KEY (id_site),
    CONSTRAINT uk_site_code UNIQUE (code_site),
    CONSTRAINT fk_site_region FOREIGN KEY (id_region) REFERENCES region (id_region)
);

CREATE TABLE cellule (
    id_cellule    NUMBER GENERATED ALWAYS AS IDENTITY,
    code_cellule  VARCHAR2(30) NOT NULL,
    id_site       NUMBER       NOT NULL,
    CONSTRAINT pk_cellule PRIMARY KEY (id_cellule),
    CONSTRAINT uk_cellule_code UNIQUE (code_cellule),
    CONSTRAINT fk_cellule_site FOREIGN KEY (id_site) REFERENCES site (id_site)
);

-- ------------------------------------------------------------ import et ETL
-- Statuts : EN_COURS, REUSSI, PARTIEL (des lignes rejetées), REFUSE (format invalide),
-- ECHEC (erreur au chargement).
CREATE TABLE import_fichier (
    id_import              NUMBER GENERATED ALWAYS AS IDENTITY,
    nom_fichier            VARCHAR2(255) NOT NULL,
    empreinte_sha256       CHAR(64),
    date_import            TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    statut                 VARCHAR2(10)  DEFAULT 'EN_COURS' NOT NULL,
    nb_lignes_lues         NUMBER        DEFAULT 0 NOT NULL,
    nb_lignes_chargees     NUMBER        DEFAULT 0 NOT NULL,
    nb_lignes_rejetees     NUMBER        DEFAULT 0 NOT NULL,
    nb_lignes_corrigees    NUMBER        DEFAULT 0 NOT NULL,
    nb_doublons            NUMBER        DEFAULT 0 NOT NULL,
    nb_valeurs_manquantes  NUMBER        DEFAULT 0 NOT NULL,
    colonnes_ignorees      VARCHAR2(500),
    message_erreur         VARCHAR2(500),
    id_utilisateur         NUMBER        NOT NULL,
    CONSTRAINT pk_import_fichier PRIMARY KEY (id_import),
    CONSTRAINT ck_import_statut CHECK (statut IN ('EN_COURS', 'REUSSI', 'PARTIEL', 'REFUSE', 'ECHEC')),
    CONSTRAINT ck_import_empreinte CHECK (REGEXP_LIKE(empreinte_sha256, '^[0-9a-f]{64}$')),
    CONSTRAINT fk_import_utilisateur FOREIGN KEY (id_utilisateur) REFERENCES utilisateur (id_utilisateur)
);

CREATE TABLE rejet_ligne (
    id_rejet      NUMBER GENERATED ALWAYS AS IDENTITY,
    id_import     NUMBER         NOT NULL,
    numero_ligne  NUMBER         NOT NULL,
    contenu_brut  VARCHAR2(2000),
    motif         VARCHAR2(200)  NOT NULL,
    CONSTRAINT pk_rejet_ligne PRIMARY KEY (id_rejet),
    CONSTRAINT fk_rejet_import FOREIGN KEY (id_import) REFERENCES import_fichier (id_import)
);

-- Table de staging : reçoit les lignes propres, puis la procédure PL/SQL
-- les fusionne (MERGE) dans les tables du référentiel et dans mesure_kpi.
CREATE TABLE stg_kpi (
    id_stg            NUMBER GENERATED ALWAYS AS IDENTITY,
    id_import         NUMBER       NOT NULL,
    numero_ligne      NUMBER       NOT NULL,
    date_mesure       TIMESTAMP    NOT NULL,
    code_cellule      VARCHAR2(30) NOT NULL,
    code_site         VARCHAR2(30) NOT NULL,
    nom_region        VARCHAR2(60) NOT NULL,
    trafic_go         NUMBER,
    taux_coupure_pct  NUMBER,
    debit_mbps        NUMBER,
    latence_ms        NUMBER,
    disponibilite_pct NUMBER,
    score_qos         NUMBER,
    CONSTRAINT pk_stg_kpi PRIMARY KEY (id_stg),
    CONSTRAINT fk_stg_import FOREIGN KEY (id_import) REFERENCES import_fichier (id_import)
);

-- ------------------------------------------------------- mesures historisées
CREATE TABLE mesure_kpi (
    id_mesure          NUMBER GENERATED ALWAYS AS IDENTITY,
    id_cellule         NUMBER        NOT NULL,
    id_import          NUMBER        NOT NULL,
    date_mesure        TIMESTAMP     NOT NULL,
    trafic_go          NUMBER(14,3),
    taux_coupure_pct   NUMBER(5,2),
    debit_mbps         NUMBER(10,2),
    latence_ms         NUMBER(8,2),
    disponibilite_pct  NUMBER(5,2),
    score_qos          NUMBER(5,2),   -- score de qualité de service de 0 à 100 (RG-KPI-05), calculé par l'ETL
    CONSTRAINT pk_mesure_kpi PRIMARY KEY (id_mesure),
    CONSTRAINT uk_mesure_cellule_date UNIQUE (id_cellule, date_mesure),
    CONSTRAINT fk_mesure_cellule FOREIGN KEY (id_cellule) REFERENCES cellule (id_cellule),
    CONSTRAINT fk_mesure_import FOREIGN KEY (id_import) REFERENCES import_fichier (id_import)
);

-- ------------------------------------------- anomalies et recommandations
CREATE TABLE seuil (
    id_seuil    NUMBER GENERATED ALWAYS AS IDENTITY,
    indicateur  VARCHAR2(20) NOT NULL,
    operateur   VARCHAR2(2)  NOT NULL,
    valeur      NUMBER       NOT NULL,
    gravite     VARCHAR2(10) NOT NULL,
    actif       NUMBER(1)    DEFAULT 1 NOT NULL,
    CONSTRAINT pk_seuil PRIMARY KEY (id_seuil),
    CONSTRAINT ck_seuil_indicateur CHECK (indicateur IN ('TRAFIC', 'TAUX_COUPURE', 'DEBIT', 'LATENCE', 'DISPONIBILITE')),
    CONSTRAINT ck_seuil_operateur CHECK (operateur IN ('>', '>=', '<', '<=')),
    CONSTRAINT ck_seuil_gravite CHECK (gravite IN ('FAIBLE', 'MOYENNE', 'CRITIQUE')),
    CONSTRAINT ck_seuil_actif CHECK (actif IN (0, 1))
);

-- Paramètres de la détection par écart à l'historique (baisse du débit en %, multiplicateur
-- du taux de coupure, nombre de jours de l'historique), modifiables par l'administrateur.
CREATE TABLE parametre_detection (
    id_parametre  NUMBER GENERATED ALWAYS AS IDENTITY,
    code          VARCHAR2(40)  NOT NULL,
    libelle       VARCHAR2(150) NOT NULL,
    valeur        NUMBER        NOT NULL,
    date_maj      TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_parametre_detection PRIMARY KEY (id_parametre),
    CONSTRAINT uk_parametre_code UNIQUE (code)
);

CREATE TABLE anomalie (
    id_anomalie       NUMBER GENERATED ALWAYS AS IDENTITY,
    id_mesure         NUMBER       NOT NULL,
    id_seuil          NUMBER,
    type_detection    VARCHAR2(12) NOT NULL,
    indicateur        VARCHAR2(20) NOT NULL,
    valeur_observee   NUMBER       NOT NULL,
    valeur_reference  NUMBER,
    gravite           VARCHAR2(10) NOT NULL,
    statut            VARCHAR2(10) DEFAULT 'ACTIVE' NOT NULL,
    date_detection    TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_anomalie PRIMARY KEY (id_anomalie),
    -- une même anomalie n'est jamais créée deux fois pour la même mesure
    CONSTRAINT uk_anomalie_mesure_ind_type UNIQUE (id_mesure, indicateur, type_detection),
    CONSTRAINT fk_anomalie_mesure FOREIGN KEY (id_mesure) REFERENCES mesure_kpi (id_mesure),
    CONSTRAINT fk_anomalie_seuil FOREIGN KEY (id_seuil) REFERENCES seuil (id_seuil),
    CONSTRAINT ck_anomalie_type CHECK (type_detection IN ('SEUIL', 'HISTORIQUE')),
    CONSTRAINT ck_anomalie_indicateur CHECK (indicateur IN ('TRAFIC', 'TAUX_COUPURE', 'DEBIT', 'LATENCE', 'DISPONIBILITE')),
    CONSTRAINT ck_anomalie_gravite CHECK (gravite IN ('FAIBLE', 'MOYENNE', 'CRITIQUE')),
    CONSTRAINT ck_anomalie_statut CHECK (statut IN ('ACTIVE', 'RESOLUE'))
);

CREATE TABLE notification (
    id_notification  NUMBER GENERATED ALWAYS AS IDENTITY,
    id_utilisateur   NUMBER    NOT NULL,
    id_anomalie      NUMBER    NOT NULL,
    date_creation    TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    lue              NUMBER(1) DEFAULT 0 NOT NULL,
    CONSTRAINT pk_notification PRIMARY KEY (id_notification),
    CONSTRAINT fk_notification_utilisateur FOREIGN KEY (id_utilisateur) REFERENCES utilisateur (id_utilisateur),
    CONSTRAINT fk_notification_anomalie FOREIGN KEY (id_anomalie) REFERENCES anomalie (id_anomalie),
    CONSTRAINT ck_notification_lue CHECK (lue IN (0, 1))
);

CREATE TABLE regle_recommandation (
    id_regle            NUMBER GENERATED ALWAYS AS IDENTITY,
    indicateur          VARCHAR2(20),   -- NULL = règle générale (utilisée à défaut de règle spécifique)
    type_detection      VARCHAR2(12),
    cause_probable      VARCHAR2(300) NOT NULL,
    action_recommandee  VARCHAR2(300) NOT NULL,
    priorite            VARCHAR2(10)  DEFAULT 'MOYENNE' NOT NULL,
    actif               NUMBER(1)     DEFAULT 1 NOT NULL,
    CONSTRAINT pk_regle_recommandation PRIMARY KEY (id_regle),
    CONSTRAINT ck_regle_priorite CHECK (priorite IN ('HAUTE', 'MOYENNE', 'BASSE')),
    CONSTRAINT ck_regle_indicateur CHECK (indicateur IS NULL OR indicateur IN ('TRAFIC', 'TAUX_COUPURE', 'DEBIT', 'LATENCE', 'DISPONIBILITE')),
    CONSTRAINT ck_regle_type CHECK (type_detection IS NULL OR type_detection IN ('SEUIL', 'HISTORIQUE')),
    CONSTRAINT ck_regle_actif CHECK (actif IN (0, 1))
);

CREATE TABLE recommandation (
    id_reco         NUMBER GENERATED ALWAYS AS IDENTITY,
    id_anomalie     NUMBER       NOT NULL,
    id_regle        NUMBER       NOT NULL,
    statut          VARCHAR2(10) DEFAULT 'A_TRAITER' NOT NULL,
    id_utilisateur  NUMBER,
    date_maj        TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_recommandation PRIMARY KEY (id_reco),
    CONSTRAINT fk_reco_anomalie FOREIGN KEY (id_anomalie) REFERENCES anomalie (id_anomalie),
    CONSTRAINT fk_reco_regle FOREIGN KEY (id_regle) REFERENCES regle_recommandation (id_regle),
    CONSTRAINT fk_reco_utilisateur FOREIGN KEY (id_utilisateur) REFERENCES utilisateur (id_utilisateur),
    CONSTRAINT ck_reco_statut CHECK (statut IN ('A_TRAITER', 'EN_COURS', 'TRAITEE'))
);

-- ------------------------------------------------------------ journal d'audit
-- Qui a fait quoi et quand, avec l'ancienne et la nouvelle valeur. L'application ne fait
-- qu'ajouter des lignes : ni modification ni suppression (voir 03_droits.sql).
-- table_concernee et id_ligne disent quelle ligne a changé (par exemple MESURE_KPI et id_mesure).
CREATE TABLE journal_audit (
    id_journal       NUMBER GENERATED ALWAYS AS IDENTITY,
    date_action      TIMESTAMP      DEFAULT SYSTIMESTAMP NOT NULL,
    id_utilisateur   NUMBER,          -- auteur (vide pour une action du système)
    action           VARCHAR2(40)   NOT NULL,
    table_concernee  VARCHAR2(30),
    id_ligne         NUMBER,
    ancienne_valeur  VARCHAR2(4000),
    nouvelle_valeur  VARCHAR2(4000),
    CONSTRAINT pk_journal_audit PRIMARY KEY (id_journal),
    CONSTRAINT fk_journal_utilisateur FOREIGN KEY (id_utilisateur) REFERENCES utilisateur (id_utilisateur)
);

-- ------------------------------------------------------------------- index
-- Performance du tableau de bord (agrégats par date, cellule, région) et des clés étrangères.
CREATE INDEX idx_mesure_date        ON mesure_kpi (date_mesure);
CREATE INDEX idx_mesure_import      ON mesure_kpi (id_import);
CREATE INDEX idx_cellule_site       ON cellule (id_site);
CREATE INDEX idx_site_region        ON site (id_region);
CREATE INDEX idx_stg_import         ON stg_kpi (id_import);
CREATE INDEX idx_rejet_import       ON rejet_ligne (id_import);
CREATE INDEX idx_import_utilisateur ON import_fichier (id_utilisateur);
CREATE INDEX idx_anomalie_statut    ON anomalie (statut, gravite);
CREATE INDEX idx_reco_anomalie      ON recommandation (id_anomalie);
CREATE INDEX idx_notif_utilisateur  ON notification (id_utilisateur, lue);
CREATE INDEX idx_notif_anomalie     ON notification (id_anomalie);
CREATE INDEX idx_jeton_utilisateur  ON jeton_reinitialisation (id_utilisateur);
CREATE INDEX idx_import_empreinte   ON import_fichier (empreinte_sha256);
CREATE INDEX idx_journal_date       ON journal_audit (date_action);
CREATE INDEX idx_journal_utilisateur ON journal_audit (id_utilisateur);

