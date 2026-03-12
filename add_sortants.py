"""
Ajoute l'information "candidat sortant" et la nuance politique 2020 aux données 2026.

Sources :
- Répertoire National des Élus (maires en poste) → qui est le maire actuel par commune
- Résultats municipales 2020 → nuance politique du maire élu en 2020

Logique :
1. Parse les résultats 2020 → pour chaque commune : nom/prénom du maire élu + nuance 2020
2. Croise avec les candidats 2026 par (code commune + nom de famille normalisé)
3. Flag "sortant" + ajoute la nuance 2020
"""

import csv
import unicodedata
from pathlib import Path

import duckdb
import polars as pl

DATA_DIR = Path(__file__).parent / "data"
DB_PATH = DATA_DIR / "elections.duckdb"


def normalize(s: str) -> str:
    """Normalise un nom pour la comparaison (majuscules, sans accents, sans tirets)."""
    s = s.upper().strip()
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("-", " ").replace("'", " ").replace("  ", " ")
    return s


def parse_resultats_2020() -> dict:
    """Parse les résultats 2020 et retourne {code_commune: {nom, prenom, nuance, voix, liste}}."""
    elus_2020 = {}
    BLOC_SIZE = 12  # colonnes par candidat
    BLOC_START = 18  # première colonne du premier bloc

    with open(DATA_DIR / "resultats_2020_1000plus.txt", "r", encoding="latin-1") as f:
        reader = csv.reader(f, delimiter="\t")
        next(reader)  # skip header

        for row in reader:
            code_dept = row[0].zfill(2)
            code_commune_raw = row[2]
            # Reconstituer le code INSEE (dept + commune sur 3 chiffres)
            if code_dept in ("2A", "2B"):
                code_insee = code_dept + code_commune_raw.zfill(3)
            elif len(code_dept) == 3:  # DOM-TOM
                code_insee = code_dept + code_commune_raw.zfill(2)
            else:
                code_insee = code_dept + code_commune_raw.zfill(3)

            # Parcourir les blocs candidats, trouver celui avec le plus de sièges
            best = None
            i = BLOC_START
            while i + BLOC_SIZE <= len(row):
                panneau = row[i].strip()
                if not panneau:
                    break
                nuance = row[i + 1].strip()
                sexe = row[i + 2].strip()
                nom = row[i + 3].strip()
                prenom = row[i + 4].strip()
                liste = row[i + 5].strip()
                sieges_str = row[i + 6].strip()
                try:
                    sieges = int(sieges_str) if sieges_str else 0
                except ValueError:
                    i += BLOC_SIZE
                    continue

                if best is None or sieges > best["sieges"]:
                    best = {
                        "nom": nom,
                        "prenom": prenom,
                        "sexe": sexe,
                        "nuance_2020": nuance,
                        "liste_2020": liste,
                        "sieges": sieges,
                    }
                i += BLOC_SIZE

            if best and best["sieges"] > 0:
                elus_2020[code_insee] = best

    return elus_2020


def parse_maires_rne() -> dict:
    """Parse le RNE des maires → {code_commune: {nom, prenom}}."""
    maires = {}
    df = pl.read_csv(
        str(DATA_DIR / "elus_maires.csv"),
        separator=";",
        infer_schema_length=10000,
        schema_overrides={"Code du département": pl.Utf8, "Code de la commune": pl.Utf8},
    )
    for row in df.iter_rows(named=True):
        code = row["Code de la commune"]
        if code:
            maires[code] = {
                "nom": row["Nom de l'élu"],
                "prenom": row["Prénom de l'élu"],
            }
    return maires


def main():
    print("📥 Parsing des résultats municipales 2020...")
    elus_2020 = parse_resultats_2020()
    print(f"   → {len(elus_2020)} maires élus en 2020 (communes 1000+)")

    print("📥 Parsing du RNE (maires actuels)...")
    maires = parse_maires_rne()
    print(f"   → {len(maires)} maires en poste")

    # Fusionner : priorité au RNE (maire actuel), enrichi avec la nuance 2020
    print("🔗 Croisement maires actuels + nuances 2020...")
    maires_enrichis = {}
    for code, maire in maires.items():
        entry = {"nom": maire["nom"], "prenom": maire["prenom"], "nuance_2020": None}
        # Chercher la nuance dans les résultats 2020
        if code in elus_2020:
            elu = elus_2020[code]
            # Vérifier que c'est bien le même (le maire peut avoir changé)
            if normalize(elu["nom"]) == normalize(maire["nom"]):
                entry["nuance_2020"] = elu["nuance_2020"]
            else:
                # Maire différent de l'élu 2020 (démission, décès, etc.)
                entry["nuance_2020"] = elu["nuance_2020"]  # on garde la nuance de la commune
        maires_enrichis[code] = entry

    # Pour les communes pas dans le RNE mais dans les résultats 2020
    for code, elu in elus_2020.items():
        if code not in maires_enrichis:
            maires_enrichis[code] = {
                "nom": elu["nom"],
                "prenom": elu["prenom"],
                "nuance_2020": elu["nuance_2020"],
            }

    print(f"   → {len(maires_enrichis)} communes avec info maire/nuance")
    with_nuance = sum(1 for v in maires_enrichis.values() if v["nuance_2020"])
    print(f"   → {with_nuance} avec nuance 2020")

    # Charger les candidats 2026 et matcher
    print("🔗 Matching avec les candidats 2026...")
    con = duckdb.connect(str(DB_PATH))

    candidates = con.execute("""
        SELECT code_insee, prenom, nom, nuance_politique, num_panneau
        FROM candidats_enrichis
    """).fetchall()

    sortants = []
    matched = 0
    for code_insee, prenom_2026, nom_2026, nuance_2026, num_panneau in candidates:
        is_sortant = False
        nuance_sortant_2020 = None

        if code_insee in maires_enrichis:
            maire = maires_enrichis[code_insee]
            if normalize(nom_2026) == normalize(maire["nom"]):
                is_sortant = True
                nuance_sortant_2020 = maire["nuance_2020"]
                matched += 1

        sortants.append((code_insee, num_panneau, is_sortant, nuance_sortant_2020))

    print(f"   → {matched} candidats sortants identifiés")

    # Créer une table de mapping
    con.execute("DROP TABLE IF EXISTS sortants")
    con.execute("""
        CREATE TABLE sortants (
            code_insee VARCHAR,
            num_panneau INTEGER,
            is_sortant BOOLEAN,
            nuance_2020 VARCHAR
        )
    """)
    con.executemany(
        "INSERT INTO sortants VALUES (?, ?, ?, ?)", sortants
    )

    # Recréer la vue enrichie avec l'info sortant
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
            s.is_sortant,
            s.nuance_2020 AS nuance_sortant_2020,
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
        LEFT JOIN sortants s
            ON s.code_insee = o."Code circonscription"
            AND s.num_panneau = o."Numéro de panneau"
    """)

    # Stats
    print("\n📊 Résultats :")
    print(con.sql("""
        SELECT
            SUM(is_sortant::INT) AS nb_sortants,
            SUM(CASE WHEN is_sortant AND nuance_sortant_2020 IS NOT NULL THEN 1 ELSE 0 END) AS sortants_avec_nuance_2020
        FROM candidats_enrichis
    """))

    print("\n📊 Nuances 2020 des sortants qui se représentent :")
    print(con.sql("""
        SELECT nuance_sortant_2020, COUNT(*) AS nb
        FROM candidats_enrichis
        WHERE is_sortant
        GROUP BY nuance_sortant_2020
        ORDER BY nb DESC
        LIMIT 15
    """))

    print("\n📊 Exemple de sortants avec changement de nuance :")
    print(con.sql("""
        SELECT nom_ville, prenom, nom, nuance_sortant_2020 AS nuance_2020, code_nuance AS nuance_2026
        FROM candidats_enrichis
        WHERE is_sortant AND nuance_sortant_2020 IS NOT NULL AND code_nuance IS NOT NULL
            AND nuance_sortant_2020 != code_nuance
        LIMIT 10
    """))

    con.close()
    print("\n✅ Données mises à jour ! Nouvelles colonnes dans candidats_enrichis :")
    print("   - is_sortant (bool)")
    print("   - nuance_sortant_2020 (varchar)")


if __name__ == "__main__":
    main()
