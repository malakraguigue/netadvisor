# NetAdvisor : Fichiers CSV de scénarios de test

Dans le dépôt GitHub, ce dossier va dans `data/` (organisation du dépôt, SCRUM-10).

Chaque fichier teste **un scénario précis** de l'application. Pour chacun, ce guide indique le module testé, ce qu'il faut faire et le **résultat attendu**. Si le résultat obtenu est différent, ouvrir un ticket Bug.

Format de référence (cahier des charges) : UTF-8, séparateur `;`, point décimal, dates `AAAA-MM-JJ`, 9 colonnes :
`date;cellule;site;region;trafic;taux_coupure;debit;latence;disponibilite`

Unités : `trafic` en Go/jour, `taux_coupure` en %, `debit` en Mbit/s, `latence` en ms, `disponibilite` en %.

Les numéros de ligne sont ceux d'un éditeur de texte (ligne 1 = en-tête). Ouvrir les fichiers dans un éditeur de texte plutôt qu'Excel, qui modifie les dates et les accents.

**Base vide avant chaque scénario**, sauf quand une précondition dit d'importer un autre fichier d'abord : plusieurs fichiers réutilisent les mêmes identifiants de cellule (`CELL_001`…) sur des sites différents, ce qui provoquerait des rejets SITE_INCOHERENT.

Les résultats attendus suivent le document **Règles de gestion** de l'Analyse (version du 8 décembre 2026) ; les numéros RG-xx renvoient à ce document.

---

## Seuils de gravité (Règles de gestion, section 4)

Si l'administrateur modifie ces seuils, les résultats attendus changent : le script `generer_scenarios.py` permet de recalculer les fichiers.

| Indicateur | Anomalie si | Gravité |
| --- | --- | --- |
| `taux_coupure` | > 2 % | faible : > 2 et < 3 % · moyenne : ≥ 3 et ≤ 5 % · critique : > 5 % |
| `debit` | < 10 Mbit/s | moyenne |
| `latence` | > 100 ms | moyenne |
| `disponibilite` | < 99 % | moyenne · critique si < 95 % |
| Écart à l'historique (RG-ANO-04) | débit en baisse de plus de 40 %, ou taux de coupure multiplié par 2 ou plus **et d'au moins 2 %**, par rapport à la moyenne des 7 jours précédents de la même cellule ; 7 jours d'historique minimum | moyenne |

Statuts d'un import (RG-IMP-05) : **Refusé** (format invalide, rien n'est lu), **Réussi** (aucune ligne rejetée), **Partiel** (lignes chargées et au moins une rejetée), **Échoué** (plus de 50 % des lignes rejetées ou erreur technique : rien n'est chargé). Dans la base : `REFUSE`, `REUSSI`, `PARTIEL`, `ECHEC`.

Règles de l'ETL utilisées :

| Situation | Résultat | Règle |
| --- | --- | --- |
| Date `AAAA-MM-JJ` ou `JJ/MM/AAAA`, avec ou sans heure (`HH:MM`, `HH:MM:SS`) | acceptée (convertie si `JJ/MM/AAAA`) | RG-ETL-06 |
| Autre format de date (`AAAA/MM/JJ`…), date impossible ou date future | rejetée, DATE_INVALIDE | RG-ETL-06 |
| date, cellule, site ou région vide | rejetée, MANQUANT_CLE | RG-ETL-04 |
| 1 ou 2 KPI vides | chargée avec valeurs NULL, marquée incomplète | RG-ETL-05 |
| 3 KPI vides ou plus | rejetée, TROP_DE_VIDES | RG-ETL-05 |
| Taux hors 0–100, valeur négative, latence > 5 000 ms, débit > 10 000 Mbit/s, texte (`N/A`…) | rejetée, VALEUR_INVALIDE | RG-ETL-08 |
| kbit/s, Gbit/s, s, Mo, To, symbole %, virgule décimale | converti, ligne corrigée | RG-ETL-07 |
| Cellule en minuscules ou avec espaces | corrigée (majuscules, espaces supprimés) | RG-ETL-09 |
| Cellule rattachée à un autre site que dans le référentiel | rejetée, SITE_INCOHERENT | RG-ETL-09 |
| Deux lignes identiques ; ou même cellule et même date avec d'autres valeurs | une seule gardée (la dernière), l'autre comptée en doublon | RG-ETL-02, 03 |
| Observation déjà en base, identique / avec d'autres valeurs | ignorée / remplacée et tracée | RG-ETL-13 |

Contrôle du rapport de qualité (RG-ETL-15) : lignes lues = chargées + rejetées + doublons supprimés.

---

## Vue d'ensemble

| Fichier | Module | Scénario | Résultat attendu |
| --- | --- | --- | --- |
| `01_import_nominal.csv` | M2, M4 | Import d'un fichier correct | Réussi : 50 lignes chargées, 0 rejetée, 0 anomalie |
| `02_import_colonne_manquante.csv` | M2 | Colonne `latence` absente | Refusé, message qui nomme la colonne |
| `03_import_colonnes_ordre_different.csv` | M2 | Colonnes dans un autre ordre + colonne en trop | Réussi : 50 lignes chargées, colonne en trop signalée |
| `04_import_separateur_virgule.csv` | M2 | Séparateur `,` au lieu de `;` | Refusé, message sur le séparateur attendu (`;`) |
| `05_import_fichier_vide.csv` | M2 | Fichier de 0 octet | Refusé, message « fichier vide » |
| `06_import_entete_seulement.csv` | M2 | En-tête sans données | Refusé, message « aucune ligne de données » |
| `07_import_encodage_latin1.csv` | M2 | Fichier encodé en Windows-1252 (« Tétouan ») | Réussi : Latin-1 toléré, « Tétouan » affiché correctement |
| `08_import_faux_csv.csv` | M2 | Contenu JSON avec l'extension `.csv` | Refusé, message « format non reconnu » |
| `09_etl_erreurs_qualite.csv` | M3 | 16 erreurs de qualité de données | Partiel : 44 chargées, 6 rejetées, 2 doublons supprimés, 5 corrections, 3 valeurs manquantes |
| `10_etl_tout_invalide.csv` | M3 | 10 lignes toutes invalides | Échoué : 0 chargée, 10 rejetées, données existantes intactes |
| `17_etl_plus_de_50_pct_rejets.csv` | M3 | 12 lignes invalides sur 20 (60 %) | Échoué : rien n'est chargé, pas même les 8 lignes valides |
| `18_etl_dates_et_cles.csv` | M3 | Dates avec heure, date future, même clé, KPI vides, site ou région vide | Partiel : 7 chargées, 5 rejetées, 1 doublon, 1 ligne incomplète |
| `19_etl_unites_et_bornes.csv` | M3 | Unités à convertir, symbole %, bornes 5 000 ms et 10 000 Mbit/s, `N/A` | Partiel : 9 chargées dont 6 corrigées, 3 rejetées |
| `20_etl_site_incoherent.csv` | M3 | Cellule déclarée sur un autre site (après 01) | Partiel : 2 chargées, 1 rejetée (SITE_INCOHERENT) |
| `21_etl_mise_a_jour.csv` | M3 | Valeurs déjà en base : identiques, modifiées, nouvelles (après 01) | Réussi : 5 ignorées, 5 remplacées et tracées, 5 nouvelles ; 55 mesures en base |
| `22_import_trop_gros.csv` (à générer) | M2 | Fichier de plus de 20 Mo | Refusé, message sur la taille maximale |
| `01_import_nominal.csv` (2e import) | M3 | Même fichier importé deux fois | Avertissement « fichier déjà importé », aucune ligne en double dans la base |
| `11_anomalies_seuils.csv` | M5, M6 | 6 dépassements de seuil, gravités différentes | 6 anomalies, chacune avec une recommandation |
| `12_anomalies_ecart_historique.csv` | M5 | Dégradations visibles seulement par l'historique | 0 anomalie de seuil ; écarts de débit sur CELL_002 (25–27 nov.) et de coupure sur CELL_003 (25 nov.) |
| `13_anomalies_saturation.csv` | M5, M6 | Trafic en hausse, débit en baisse, latence en hausse | Débit et latence en anomalie sur CELL_002 pendant 5 jours : saturation (RR-01) |
| `14_anomalies_valeurs_limites.csv` | M3, M5 | Valeurs exactement sur les seuils et juste au-dessus | 11 lignes chargées, 6 anomalies |
| `15_dashboard_multi_regions.csv` | M4 | 6 régions, 36 cellules, 30 jours | Moyennes et classement identiques à `15_dashboard_resultats_attendus.csv` |
| `16_performance_50000_lignes.csv` | Performance | 50 000 lignes | Traitement en moins de 60 s ; tableau de bord en moins de 3 s |
| `01_import_nominal_scores_attendus.csv` | M3 | Score de qualité de service de chaque ligne du fichier 01 | Scores calculés par l'ETL identiques (à 0,01 près) |

---

## Détail par fichier

### M2 : Import et vérification du format

**01_import_nominal.csv** : 5 cellules (Tanger, Tétouan) × 10 jours (1er au 10 novembre 2026). Toutes les valeurs sont normales.
Attendu : 50 lignes chargées, rapport de qualité à 0 erreur, l'import apparaît dans l'historique (date, auteur, 50 lignes, statut « réussi »), 0 anomalie. C'est aussi le test « aucune fausse alerte ».

**02_import_colonne_manquante.csv** : Mêmes données sans la colonne `latence`.
Attendu : statut **Refusé** ; le message indique que la colonne `latence` manque ; rien n'est chargé ; l'import refusé apparaît dans l'historique.

**03_import_colonnes_ordre_different.csv** : Les 9 colonnes dans un autre ordre, plus une colonne `commentaire` vide.
Attendu : import accepté ; les colonnes sont reconnues par leur nom ; la colonne `commentaire` est ignorée et signalée dans le rapport de qualité ; 50 lignes chargées avec les bonnes valeurs dans les bonnes colonnes.

**04_import_separateur_virgule.csv** : Séparateur `,`.
Attendu : statut **Refusé** ; le message indique le séparateur attendu (`;`). Seul le point-virgule est accepté (format du cahier des charges).

**05_import_fichier_vide.csv** : 0 octet.
Attendu : statut **Refusé**, message « le fichier est vide », pas de plantage (pas d'erreur 500).

**06_import_entete_seulement.csv** : Ligne d'en-tête seulement.
Attendu : statut **Refusé**, message « aucune ligne de données ».

**07_import_encodage_latin1.csv** : Mêmes données que 01, mais encodées en Windows-1252 (la région « Tétouan » a un accent).
Attendu : statut **Réussi** (le Latin-1 est toléré) ; la région s'affiche « Tétouan » (et non « TÃ©touan » ou « T�touan »).

**08_import_faux_csv.csv** : Contenu JSON.
Attendu : statut **Refusé**, message « format non reconnu ».

### M3 : Traitement ETL et rapport de qualité

**09_etl_erreurs_qualite.csv** : 5 cellules × 10 jours + 2 doublons = 52 lignes.

| Ligne | Erreur | Action attendue de l'ETL |
| --- | --- | --- |
| 4 | date `01/11/2026` (JJ/MM/AAAA) | corrigée en 2026-11-01 |
| 8 | date impossible `2026-13-45` | ligne rejetée, DATE_INVALIDE |
| 10 | `trafic` vide | ligne chargée avec une valeur vide, marquée incomplète |
| 13 | doublon exact de la ligne 12 | ligne supprimée |
| 17 | `disponibilite` = 150 | ligne rejetée, VALEUR_INVALIDE |
| 18 | date `04/11/2026` | corrigée en 2026-11-04 |
| 24 | `latence` vide | ligne chargée avec une valeur vide, marquée incomplète |
| 26 | `latence` avec virgule décimale | corrigée en point décimal |
| 32 | date `2026/11/06` (AAAA/MM/JJ) | ligne rejetée, DATE_INVALIDE (format non accepté) |
| 33 | `trafic` = `N/A` | ligne rejetée, VALEUR_INVALIDE (texte dans un nombre) |
| 38 | doublon exact de la ligne 37 | ligne supprimée |
| 41 | cellule ` cell_003 ` (espaces, minuscules) | corrigée en CELL_003 |
| 42 | `debit` vide | ligne chargée avec une valeur vide, marquée incomplète |
| 44 | cellule `cell_001` (minuscules) | corrigée en CELL_001 |
| 46 | `taux_coupure` = −2.5 | ligne rejetée, VALEUR_INVALIDE |
| 50 | cellule vide | ligne rejetée, MANQUANT_CLE |

Rapport de qualité attendu : statut **Partiel**, **52 lignes lues, 2 doublons supprimés, 6 lignes rejetées (2 DATE_INVALIDE, 3 VALEUR_INVALIDE, 1 MANQUANT_CLE), 5 corrections, 3 valeurs manquantes, 44 lignes chargées** (52 = 44 + 6 + 2).

**10_etl_tout_invalide.csv** : 10 lignes, chacune avec une erreur bloquante (date illisible, date du 30 février, cellule vide, disponibilité 250, taux de coupure −1 et 180, débit « rapide », latence et trafic négatifs).
Procédure : importer d'abord `01_import_nominal.csv`, puis ce fichier.
Attendu : statut **Échoué**, 0 ligne chargée, 10 rejetées, **les 50 lignes de 01 sont toujours en base et inchangées** (exigence de fiabilité).

**17_etl_plus_de_50_pct_rejets.csv** : 20 lignes (2 cellules × 10 jours), dont les 12 premières (lignes 2 à 13) sont invalides, soit 60 %.
Attendu : statut **Échoué** ; **rien n'est chargé, pas même les 8 lignes valides** (règle des 50 %) ; les 12 rejets et leur motif sont visibles dans le rapport.

**Réimport de 01_import_nominal.csv** : Importer le même fichier deux fois.
Attendu : un avertissement « fichier déjà importé » s'affiche, l'import reste possible ; la base contient toujours 50 lignes (pas de doublons entre deux imports).

**18_etl_dates_et_cles.csv** : 13 lignes, cellules CELL_001 et CELL_002 (Site_Tanger_01).

| Ligne | Contenu | Attendu |
| --- | --- | --- |
| 2 | date `2026-11-01 08:00` | chargée (heure HH:MM) |
| 3 | date `2026-11-01 14:30:00` | chargée (heure HH:MM:SS) |
| 4 | date `01/11/2026 20:00` | chargée, corrigée en 2026-11-01 20:00 |
| 5 | CELL_001, 2026-11-02 | doublon supprimé : même clé que la ligne 7 avec d'autres valeurs, la dernière est gardée |
| 6 | CELL_002, 2026-11-02 | chargée |
| 7 | CELL_001, 2026-11-02 (coupure 1,1, débit 26,5) | chargée : c'est elle qui est en base |
| 8 | date `2027-06-15` | rejetée, DATE_INVALIDE (date future) |
| 9 | trafic, débit et latence vides | rejetée, TROP_DE_VIDES |
| 10 | trafic et latence vides | chargée avec 2 valeurs NULL, marquée incomplète |
| 11 | site vide | rejetée, MANQUANT_CLE |
| 12 | région vide | rejetée, MANQUANT_CLE |
| 13 | date `2026/11/07` | rejetée, DATE_INVALIDE (format non accepté) |
| 14 | ligne normale | chargée |

Rapport attendu : **Partiel**, 13 lues, 7 chargées, 5 rejetées, 1 doublon supprimé, 1 correction, 1 ligne incomplète (13 = 7 + 5 + 1).

**19_etl_unites_et_bornes.csv** : 12 lignes, 12 cellules (Rabat), 1er novembre 2026. Les unités sont écrites dans la valeur, après le nombre (hypothèse à confirmer avec le domaine « Données »).

| Ligne | Contenu | Attendu |
| --- | --- | --- |
| 2 | debit `5200 kbit/s` | corrigée : 5,2 Mbit/s |
| 3 | debit `0,03 Gbit/s` | corrigée : 30 Mbit/s |
| 4 | latence `0,045 s` | corrigée : 45 ms |
| 5 | trafic `307200 Mo` | corrigée : 300 Go |
| 6 | trafic `0,3 To` | corrigée : 307,2 Go |
| 7 | taux_coupure `1,2 %`, disponibilite `99,9 %` | corrigée : 1,2 et 99,9 |
| 8 | latence `5000` | chargée (borne haute valide) |
| 9 | latence `5001` | rejetée, VALEUR_INVALIDE |
| 10 | debit `10000` | chargée (borne haute valide) |
| 11 | debit `10001` | rejetée, VALEUR_INVALIDE |
| 12 | trafic `N/A` | rejetée, VALEUR_INVALIDE |
| 13 | ligne normale | chargée |

Rapport attendu : **Partiel**, 12 lues, 9 chargées dont 6 corrigées, 3 rejetées. Les lignes 2 et 8 déclenchent ensuite des anomalies (débit < 10, latence > 100) : elles ne concernent pas ce test.

**20_etl_site_incoherent.csv** : à importer **après 01**. 3 lignes du 11 novembre 2026.
- Ligne 2 : CELL_001 déclarée sur `Site_Tetouan_01` alors qu'elle appartient à `Site_Tanger_01` : rejetée, SITE_INCOHERENT.
- Ligne 3 : CELL_002 sur son bon site : chargée.
- Ligne 4 : CELL_006, nouvelle cellule : chargée et créée dans le référentiel (RG-ETL-10).

Rapport attendu : **Partiel**, 2 chargées, 1 rejetée ; le référentiel compte 6 cellules.

**21_etl_mise_a_jour.csv** : à importer **après 01**. 15 lignes.
- Lignes 2 à 6 : les 5 mesures du 10 novembre, identiques à la base : ignorées.
- Lignes 7 à 11 : les 5 mesures du 9 novembre avec un taux de coupure augmenté de 0,5 : elles remplacent les valeurs en base, et l'ancienne valeur est tracée dans le journal.
- Lignes 12 à 16 : 5 nouvelles mesures du 11 novembre : chargées.

Attendu : **Réussi** ; 55 mesures en base ; 5 remplacements tracés dans le journal.

**22_import_trop_gros.csv** : il n'est pas dans l'archive, à cause de sa taille. Pour le créer : `python generer_scenarios.py dossier --gros-fichier` (environ 27 Mo, 400 000 lignes).
Attendu : statut **Refusé** avant tout traitement, message sur la taille maximale (20 Mo).

### M5 / M6 : Anomalies et recommandations

**11_anomalies_seuils.csv** : 5 cellules × 10 jours, 6 anomalies injectées.

| Ligne | Cellule | Date | Valeur | Gravité attendue | Recommandation attendue (Règles de gestion, section 5) |
| --- | --- | --- | --- | --- | --- |
| 37 | CELL_001 | 2026-11-08 | taux_coupure 2,5 % | faible | RR-02 : vérifier le handover et le voisinage, mesures terrain |
| 38 | CELL_002 | 2026-11-08 | taux_coupure 4,0 % | moyenne | RR-02 |
| 39 | CELL_003 | 2026-11-08 | taux_coupure 8,2 % | critique | RR-02 (notification aux analystes et responsables) |
| 45 | CELL_004 | 2026-11-09 | latence 140 ms | moyenne | RR-04 : vérifier le lien de transmission du site |
| 46 | CELL_005 | 2026-11-09 | disponibilite 93,5 % | critique | RR-03 : contrôler les alarmes, intervention terrain (notification) |
| 51 | CELL_005 | 2026-11-10 | debit 6,0 Mbit/s | moyenne | RR-05 : analyser les interférences, revoir les paramètres radio |

Attendu : exactement 6 anomalies actives, aucune autre ; chacune a une cause probable et au moins une recommandation ; le responsable peut passer chaque recommandation à « en cours » puis « traitée ».

**12_anomalies_ecart_historique.csv** : 3 cellules (Tanger) × 30 jours. À partir du 25 novembre :
- CELL_002 : débit divisé par 2 (de 30 à 15 Mbit/s environ, minimum 14,4), donc **toujours au-dessus du seuil de 10** ;
- CELL_003 : taux de coupure multiplié par environ 4 (de 0,45 à 1,6–1,85 % environ), donc **sous le plancher de 2 %**, sauf le 25 novembre où il vaut **exactement 2,00 %** ;
- CELL_001 : normale.

Attendu :
- 0 anomalie par seuil (2,00 % n'est pas strictement supérieur à 2 %) ;
- CELL_002 : anomalie d'écart de débit les 25, 26 et 27 novembre (ensuite la moyenne des 7 jours s'adapte à la nouvelle valeur) ;
- CELL_003 : anomalie d'écart de coupure **le 25 novembre seulement** (multiplié par plus de 2 et au moins 2 %) ; les jours suivants, la valeur reste sous le plancher de 2 % : pas d'anomalie ;
- CELL_001 : aucune anomalie ;
- recommandation RR-06 pour chaque anomalie d'écart.

**13_anomalies_saturation.csv** : 3 cellules (Casablanca) × 14 jours. Du 10 au 14 novembre, CELL_002 a un trafic multiplié par 1,8, un débit divisé par 5 (6 à 7,6 Mbit/s) et une latence multipliée par 2,5 (122 à 130 ms).
Attendu : anomalies de débit et de latence sur CELL_002 les 5 jours ; règle **RR-01** (débit et latence en anomalie sur la même cellule) : cause « saturation de la cellule », action « extension de capacité ».

**14_anomalies_valeurs_limites.csv** : 11 cellules (Rabat), 1 jour. Teste les comparaisons strictes (`>` ou `≥`).

| Ligne | Cellule | Valeur testée | Attendu |
| --- | --- | --- | --- |
| 2 | CELL_001 | taux_coupure = 2.00 | pas d'anomalie (égal au seuil) |
| 3 | CELL_002 | taux_coupure = 2.01 | anomalie |
| 4 | CELL_003 | debit = 10.0 | pas d'anomalie |
| 5 | CELL_004 | debit = 9.9 | anomalie |
| 6 | CELL_005 | latence = 100 | pas d'anomalie |
| 7 | CELL_006 | latence = 101 | anomalie |
| 8 | CELL_007 | disponibilite = 99.00 | pas d'anomalie |
| 9 | CELL_008 | disponibilite = 98.99 | anomalie |
| 10 | CELL_009 | taux_coupure = 0 et disponibilite = 100 | ligne valide, pas d'anomalie |
| 11 | CELL_010 | taux_coupure = 100 | ligne valide (borne), anomalie critique |
| 12 | CELL_011 | disponibilite = 0 | ligne valide (borne), anomalie critique |

Attendu : 11 lignes chargées, 0 rejetée, 6 anomalies.

### M4 : Tableau de bord

**15_dashboard_multi_regions.csv** : 6 régions (Tanger, Tétouan, Casablanca, Rabat, Marrakech, Fès) × 2 sites × 3 cellules = 36 cellules, sur 30 jours = 1 080 lignes. Aucune anomalie, mais 3 cellules sont nettement moins bonnes que les autres.
Attendu :
- les moyennes par région du tableau de bord correspondent à `15_dashboard_resultats_attendus.csv` (à 0,01 près) ;
- le classement des cellules les moins performantes (taux de coupure moyen sur 30 jours) commence par **CELL_014 (1,73 %), CELL_027 (1,46 %), CELL_005 (1,35 %)** ;
- les filtres par région, site, cellule et période modifient bien les chiffres (comparer avec un calcul dans Excel sur le même filtre).

### Performance

**16_performance_50000_lignes.csv** : 500 cellules × 100 jours (1er août au 8 novembre 2026) = 50 000 lignes, valeurs normales. Les dates sont dans le passé, car une date future est rejetée.
Attendu : import + ETL en **moins de 60 secondes** ; tableau de bord affiché en **moins de 3 secondes** après import. Noter les temps mesurés dans le plan de tests.

---

### Score de qualité de service

**01_import_nominal_scores_attendus.csv** : le score attendu (RG-KPI-05) de chacune des 50 lignes du fichier 01, entre 83,15 et 91,83.
Formule : 0,30 × disponibilité + 0,30 × coupure + 0,20 × latence + 0,20 × débit, chaque composante ramenée sur 0–100 avec les bornes (0 puis 100) : disponibilité 95 % puis 99,9 % ; coupure 5 % puis 0 % ; latence 100 ms puis 20 ms ; débit 10 puis 20 Mbit/s.
Attendu : les scores calculés par l'ETL sont identiques à 0,01 près.

---

## Fichiers annexes

- `15_dashboard_resultats_attendus.csv` : moyennes par région et top 5 des cellules pour le fichier 15.
- `verifier_scenarios.py` : recalcule les résultats attendus directement à partir des CSV, selon les règles de gestion, et les compare à `resultats_attendus.json` (`python verifier_scenarios.py dossier`).
- `exemple_kpi_reseau.csv` et `erreurs_et_anomalies.txt` : fichier d'exemple de 52 lignes (ticket SCRUM-13), pour les tests rapides.
- `resultats_attendus.json` : tous les résultats attendus, lisibles par un test automatique.
- `generer_scenarios.py` : script qui recrée tous les fichiers à l'identique (`python generer_scenarios.py dossier`, ajouter `--gros-fichier` pour le fichier 22).
