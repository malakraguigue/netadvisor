"""Accès Oracle des recommandations (US-27 à US-29)."""

from sqlalchemy import text
from app.etl.staging import SCHEMA as S


def generer(c):
    ids = c.execute(
        text(f"""
            SELECT id_anomalie
            FROM {S}.anomalie
            WHERE statut = 'ACTIVE'
            FOR UPDATE
        """)
    ).scalars().all()

    total = 0

    for ident in ids:

        existe = c.execute(
            text(f"""
                SELECT COUNT(*)
                FROM {S}.recommandation
                WHERE id_anomalie = :id
            """),
            {"id": ident}
        ).scalar_one()

        if existe:
            continue

        regle = c.execute(
            text(f"""
                SELECT id_regle FROM (
                    SELECT r.id_regle
                    FROM {S}.regle_recommandation r
                    JOIN {S}.anomalie a
                        ON a.id_anomalie = :id
                    WHERE r.actif = 1
                    AND (
                        r.indicateur IS NULL
                        OR r.indicateur = a.indicateur
                    )
                    AND (
                        r.type_detection IS NULL
                        OR r.type_detection = a.type_detection
                    )
                    ORDER BY
                        CASE
                            WHEN r.indicateur IS NULL THEN 1
                            ELSE 0
                        END,
                        CASE
                            WHEN r.type_detection IS NULL THEN 1
                            ELSE 0
                        END,
                        r.id_regle
                )
                WHERE ROWNUM = 1
            """),
            {"id": ident}
        ).scalar()

        if regle is not None:
            c.execute(
                text(f"""
                    INSERT INTO {S}.recommandation
                        (id_anomalie, id_regle)
                    VALUES (:a, :r)
                """),
                {"a": ident, "r": regle}
            )

            total += 1

    return total


SELECT = f"""
    SELECT
        r.id_reco,
        r.id_anomalie,
        r.id_regle,
        r.statut,
        r.id_utilisateur,
        r.date_maj,
        g.cause_probable,
        g.action_recommandee,
        g.priorite,
        a.indicateur,
        a.gravite,
        a.valeur_observee,
        a.type_detection,
        a.date_detection,
        c.code_cellule,
        s.code_site
    FROM {S}.recommandation r
    JOIN {S}.regle_recommandation g
        ON g.id_regle = r.id_regle
    JOIN {S}.anomalie a
        ON a.id_anomalie = r.id_anomalie
    JOIN {S}.mesure_kpi m
        ON m.id_mesure = a.id_mesure
    JOIN {S}.cellule c
        ON c.id_cellule = m.id_cellule
    JOIN {S}.site s
        ON s.id_site = c.id_site
"""


def lister(c, statut=None, priorite=None):
    conditions = []
    params = {}

    for nom, valeur, colonne in [
        ("statut", statut, "r.statut"),
        ("priorite", priorite, "g.priorite")
    ]:
        if valeur:
            conditions.append(f"{colonne} = :{nom}")
            params[nom] = valeur

    where = (
        " WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    resultat = c.execute(
        text(
            SELECT + where +
            " ORDER BY r.date_maj DESC, r.id_reco DESC"
        ),
        params
    ).mappings()

    return [dict(ligne) for ligne in resultat]


def modifier(c, ident, statut, auteur):

    ancien = c.execute(
        text(f"""
            SELECT statut
            FROM {S}.recommandation
            WHERE id_reco = :id
            FOR UPDATE
        """),
        {"id": ident}
    ).scalar()

    if ancien is None:
        return None

    if ancien != statut:

        c.execute(
            text(f"""
                UPDATE {S}.recommandation
                SET statut = :statut,
                    id_utilisateur = :auteur,
                    date_maj = SYSTIMESTAMP
                WHERE id_reco = :id
            """),
            {
                "statut": statut,
                "auteur": auteur,
                "id": ident
            }
        )

        c.execute(
            text(f"""
                INSERT INTO {S}.journal_audit (
                    id_utilisateur,
                    action,
                    table_concernee,
                    id_ligne,
                    ancienne_valeur,
                    nouvelle_valeur
                )
                VALUES (
                    :auteur,
                    'RECO_STATUT_MODIFIE',
                    'RECOMMANDATION',
                    :id,
                    :avant,
                    :apres
                )
            """),
            {
                "auteur": auteur,
                "id": ident,
                "avant": ancien,
                "apres": statut
            }
        )

    resultat = c.execute(
        text(SELECT + " WHERE r.id_reco = :id"),
        {"id": ident}
    ).mappings().one()

    return dict(resultat)