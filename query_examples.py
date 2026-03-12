"""
Exemples de requêtes sur les données scrappées.
Lance après scrape.py et extract.py.
"""

from pathlib import Path
import duckdb

DB_PATH = Path(__file__).parent / "data" / "elections.duckdb"


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    print("=" * 60)
    print("📊 STATISTIQUES GÉNÉRALES")
    print("=" * 60)
    print(con.sql("""
        SELECT
            COUNT(DISTINCT departement_id) AS nb_departements,
            COUNT(DISTINCT commune_id) AS nb_communes,
            COUNT(*) AS nb_candidats,
            SUM(has_pdf::INT) AS nb_avec_pdf
        FROM candidats
    """))

    print("\n📊 TOP 10 départements par nombre de candidats")
    print(con.sql("""
        SELECT departement_id, departement_nom,
               COUNT(*) AS nb_candidats,
               SUM(has_pdf::INT) AS nb_avec_pdf
        FROM candidats
        GROUP BY departement_id, departement_nom
        ORDER BY nb_candidats DESC
        LIMIT 10
    """))

    print("\n📊 Nombre moyen de listes par commune")
    print(con.sql("""
        SELECT
            ROUND(AVG(nb), 1) AS moyenne_listes,
            MEDIAN(nb) AS mediane,
            MAX(nb) AS max_listes
        FROM (
            SELECT commune_id, COUNT(*) AS nb
            FROM candidats GROUP BY commune_id
        )
    """))

    print("\n📊 Communes avec le plus de listes")
    print(con.sql("""
        SELECT commune_nom, departement_nom, COUNT(*) AS nb_listes
        FROM candidats
        GROUP BY commune_id, commune_nom, departement_nom
        ORDER BY nb_listes DESC
        LIMIT 10
    """))

    # Requêtes sur le texte (après extract.py)
    try:
        con.sql("SELECT 1 FROM professions_de_foi LIMIT 1")
        has_text = True
    except Exception:
        has_text = False

    if has_text:
        print("\n" + "=" * 60)
        print("🔍 RECHERCHE DANS LES PROFESSIONS DE FOI")
        print("=" * 60)

        print("\n🔍 Recherche full-text : 'écologie' ou 'environnement'")
        print(con.sql("""
            SELECT c.candidat, c.commune_nom, c.departement_nom,
                   LENGTH(p.texte) AS taille_texte
            FROM candidats c
            JOIN professions_de_foi p ON c.pdf_id = p.pdf_id
            WHERE LOWER(p.texte) LIKE '%écologi%'
               OR LOWER(p.texte) LIKE '%environnement%'
            LIMIT 15
        """))

        print("\n🔍 Mots les plus fréquents dans les professions de foi")
        print(con.sql("""
            WITH words AS (
                SELECT UNNEST(string_split(
                    LOWER(regexp_replace(texte, '[^a-zàâäéèêëïîôùûüÿçœæ ]', ' ', 'g')),
                    ' '
                )) AS mot
                FROM professions_de_foi
                WHERE nb_chars > 100
            )
            SELECT mot, COUNT(*) AS freq
            FROM words
            WHERE LENGTH(mot) > 4
            GROUP BY mot
            ORDER BY freq DESC
            LIMIT 20
        """))

    con.close()


if __name__ == "__main__":
    main()
