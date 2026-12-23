-- NetAdvisor : données de départ (rôles, seuils, paramètres, règles de recommandation, administrateur)
ALTER SESSION SET CONTAINER = FREEPDB1;
ALTER SESSION SET CURRENT_SCHEMA = NETADVISOR_OWNER;

INSERT INTO role (code, libelle) VALUES ('ANALYSTE', 'Analyste réseau');
INSERT INTO role (code, libelle) VALUES ('RESPONSABLE', 'Responsable technique');
INSERT INTO role (code, libelle) VALUES ('ADMIN', 'Administrateur');

-- Seuils (valeurs des scénarios de test)
INSERT INTO seuil (indicateur, operateur, valeur, gravite) VALUES ('TAUX_COUPURE', '>', 2, 'FAIBLE');
INSERT INTO seuil (indicateur, operateur, valeur, gravite) VALUES ('TAUX_COUPURE', '>=', 3, 'MOYENNE');
INSERT INTO seuil (indicateur, operateur, valeur, gravite) VALUES ('TAUX_COUPURE', '>', 5, 'CRITIQUE');
INSERT INTO seuil (indicateur, operateur, valeur, gravite) VALUES ('DEBIT', '<', 10, 'MOYENNE');
INSERT INTO seuil (indicateur, operateur, valeur, gravite) VALUES ('LATENCE', '>', 100, 'MOYENNE');
INSERT INTO seuil (indicateur, operateur, valeur, gravite) VALUES ('DISPONIBILITE', '<', 99, 'MOYENNE');
INSERT INTO seuil (indicateur, operateur, valeur, gravite) VALUES ('DISPONIBILITE', '<', 95, 'CRITIQUE');

-- Paramètres de la détection par écart à l'historique
INSERT INTO parametre_detection (code, libelle, valeur) VALUES ('BAISSE_DEBIT_PCT', 'Baisse du débit par rapport à la moyenne (%)', 40);
INSERT INTO parametre_detection (code, libelle, valeur) VALUES ('MULT_TAUX_COUPURE', 'Multiplicateur du taux de coupure par rapport à la moyenne', 2);
INSERT INTO parametre_detection (code, libelle, valeur) VALUES ('NB_JOURS_HISTORIQUE', 'Nombre de jours de l''historique (même cellule)', 7);

-- Règles de recommandation : textes provisoires à remplacer par ceux de Dounia
-- (priorité MOYENNE par défaut pour toutes, à remplacer aussi par celle de Dounia)
INSERT INTO regle_recommandation (indicateur, type_detection, cause_probable, action_recommandee)
VALUES ('TAUX_COUPURE', NULL, 'Instabilité de la liaison radio ou saturation de la cellule', 'Vérifier l''état de la cellule et les alarmes du site');
INSERT INTO regle_recommandation (indicateur, type_detection, cause_probable, action_recommandee)
VALUES ('DEBIT', NULL, 'Cellule saturée ou lien de transmission dégradé', 'Contrôler la charge de la cellule et le lien de transmission');
INSERT INTO regle_recommandation (indicateur, type_detection, cause_probable, action_recommandee)
VALUES ('LATENCE', NULL, 'Congestion sur le réseau de transport', 'Analyser le trajet réseau et la congestion');
INSERT INTO regle_recommandation (indicateur, type_detection, cause_probable, action_recommandee)
VALUES ('DISPONIBILITE', NULL, 'Panne partielle ou maintenance non planifiée', 'Vérifier l''alimentation et les équipements du site');
INSERT INTO regle_recommandation (indicateur, type_detection, cause_probable, action_recommandee)
VALUES ('TRAFIC', NULL, 'Variation anormale de la demande', 'Comparer avec les semaines précédentes et les événements locaux');
-- RR-99 : règle générale unique, utilisée quand aucune règle ne correspond
INSERT INTO regle_recommandation (indicateur, type_detection, cause_probable, action_recommandee)
VALUES (NULL, NULL, 'Cause non déterminée automatiquement', 'Analyse manuelle requise');

-- Compte administrateur de développement : identifiant admin, mot de passe ChangeMe!2026
-- (hash bcrypt). À changer dès la première connexion, et ne jamais utiliser en production.
-- mot_de_passe_a_changer vaut 1 par défaut : le changement est demandé à la première connexion.
INSERT INTO utilisateur (nom_utilisateur, mot_de_passe_hash, nom_complet, id_role)
SELECT 'admin', '$2b$12$sVkkce78TvLIxygPMBplR.FT/1ZYFXyIs5GuBv2HYWqLWa.F2K/PW', 'Administrateur', id_role FROM role WHERE code = 'ADMIN';

COMMIT;
