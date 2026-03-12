"""
Construit la base de données enrichie :
- Candidatures officielles (data.gouv.fr) : nom, prénom, genre, nuance politique
- Professions de foi (programme-candidats.interieur.gouv.fr) : texte extrait des PDFs

Produit la table `candidats_enrichis` avec les colonnes demandées :
  Code INSEE | Nom de Ville | Prénom Candidat | Nom Candidat | Genre | Nuance politique | Profession de foi
"""

from pathlib import Path

import duckdb
import polars as pl

DATA_DIR = Path(__file__).parent / "data"
DB_PATH = DATA_DIR / "elections.duckdb"
CSV_OFFICIEL = DATA_DIR / "candidatures_officielles.csv"


def main():
    con = duckdb.connect(str(DB_PATH))

    # 1. Importer le CSV officiel (têtes de liste uniquement)
    print("📥 Import du CSV officiel des candidatures...")
    df_officiel = pl.read_csv(
        str(CSV_OFFICIEL),
        separator=";",
        infer_schema_length=10000,
        schema_overrides={
            "Code département": pl.Utf8,
            "Code circonscription": pl.Utf8,
            "Numéro de panneau": pl.Int32,
            "Ordre": pl.Int32,
        },
    )

    print(f"   → {len(df_officiel)} lignes totales (tous candidats, toutes communes)")

    # Filtrer les têtes de liste
    tetes_de_liste = df_officiel.filter(pl.col("Tête de liste") == "OUI")
    print(f"   → {len(tetes_de_liste)} têtes de liste")

    con.execute("DROP TABLE IF EXISTS candidatures_officielles")
    con.execute("CREATE TABLE candidatures_officielles AS SELECT * FROM tetes_de_liste")

    # 2. Construire la vue enrichie avec jointure sur les professions de foi
    print("🔗 Jointure candidatures + professions de foi...")

    # Vérifier si la table professions_de_foi existe
    has_pf = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'professions_de_foi'"
    ).fetchone()[0]

    if has_pf:
        con.execute("DROP VIEW IF EXISTS candidats_enrichis")
        con.execute("""
            CREATE VIEW candidats_enrichis AS
            SELECT
                o."Code circonscription" AS code_insee,
                o."Circonscription" AS nom_ville,
                o."Prénom sur le bulletin de vote" AS prenom,
                o."Nom sur le bulletin de vote" AS nom,
                CASE o."Sexe"
                    WHEN 'M' THEN 'Homme'
                    WHEN 'F' THEN 'Femme'
                    ELSE o."Sexe"
                END AS genre,
                o."Code nuance de liste" AS code_nuance,
                o."Nuance de liste" AS nuance_politique,
                o."Libellé de la liste" AS nom_liste,
                o."Numéro de panneau" AS num_panneau,
                o."Code département" AS code_departement,
                o."Département" AS departement,
                p.texte AS profession_de_foi,
                CASE WHEN p.texte IS NOT NULL AND LENGTH(p.texte) > 0
                     THEN TRUE ELSE FALSE
                END AS has_profession_de_foi,
                c.pdf_id
            FROM candidatures_officielles o
            LEFT JOIN candidats c
                ON c.commune_id = o."Code circonscription"
                AND c.num_panneau = o."Numéro de panneau"
            LEFT JOIN professions_de_foi p
                ON p.pdf_id = c.pdf_id
        """)
    else:
        con.execute("DROP VIEW IF EXISTS candidats_enrichis")
        con.execute("""
            CREATE VIEW candidats_enrichis AS
            SELECT
                o."Code circonscription" AS code_insee,
                o."Circonscription" AS nom_ville,
                o."Prénom sur le bulletin de vote" AS prenom,
                o."Nom sur le bulletin de vote" AS nom,
                CASE o."Sexe"
                    WHEN 'M' THEN 'Homme'
                    WHEN 'F' THEN 'Femme'
                    ELSE o."Sexe"
                END AS genre,
                o."Code nuance de liste" AS code_nuance,
                o."Nuance de liste" AS nuance_politique,
                o."Libellé de la liste" AS nom_liste,
                o."Numéro de panneau" AS num_panneau,
                o."Code département" AS code_departement,
                o."Département" AS departement,
                NULL AS profession_de_foi,
                FALSE AS has_profession_de_foi,
                NULL AS pdf_id
            FROM candidatures_officielles o
        """)

    # 3. Stats
    print("\n📊 Statistiques de la base enrichie :")
    print(con.sql("""
        SELECT
            COUNT(*) AS nb_tetes_de_liste,
            COUNT(DISTINCT code_insee) AS nb_communes,
            COUNT(DISTINCT code_departement) AS nb_departements,
            SUM(has_profession_de_foi::INT) AS nb_avec_profession_de_foi,
            COUNT(DISTINCT nuance_politique) AS nb_nuances
        FROM candidats_enrichis
    """))

    print("\n📊 Répartition par nuance politique :")
    print(con.sql("""
        SELECT
            code_nuance,
            nuance_politique,
            COUNT(*) AS nb_listes,
            SUM(has_profession_de_foi::INT) AS nb_avec_pf
        FROM candidats_enrichis
        WHERE nuance_politique IS NOT NULL
        GROUP BY code_nuance, nuance_politique
        ORDER BY nb_listes DESC
        LIMIT 15
    """))

    print("\n📊 Répartition par genre :")
    print(con.sql("""
        SELECT genre, COUNT(*) AS nb, ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS pct
        FROM candidats_enrichis
        GROUP BY genre
    """))

    # 4. Export CSV enrichi
    export_path = DATA_DIR / "candidats_enrichis.csv"
    con.execute(f"""
        COPY (
            SELECT code_insee, nom_ville, prenom, nom, genre,
                   code_nuance, nuance_politique, nom_liste,
                   code_departement, departement,
                   has_profession_de_foi, pdf_id
            FROM candidats_enrichis
        ) TO '{export_path}' (HEADER, DELIMITER ',')
    """)
    print(f"\n💾 CSV exporté : {export_path}")

    con.close()
    print("\n✅ Base enrichie prête ! Utilise 'candidats_enrichis' dans DuckDB.")


if __name__ == "__main__":
    main()
