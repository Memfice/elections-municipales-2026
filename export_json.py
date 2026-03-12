"""Export DuckDB election data to JSON files for the Leaflet map."""

import json
import duckdb
from collections import defaultdict

DB_PATH = "data/elections.duckdb"
CANDIDATS_JSON = "data/candidats.json"
PROFESSIONS_JSON = "data/professions_de_foi.json"

NUANCE_TO_FAMILLE = {
    # Gauche
    "LCOM": "Gauche", "LDVG": "Gauche", "LECO": "Gauche", "LEXG": "Gauche",
    "LFI": "Gauche", "LSOC": "Gauche", "LUG": "Gauche", "LVEC": "Gauche",
    # Centre
    "LDVC": "Centre", "LHOR": "Centre", "LMDM": "Centre", "LREN": "Centre", "LUC": "Centre",
    # Droite
    "LDVD": "Droite", "LLR": "Droite", "LREC": "Droite", "LUD": "Droite",
    "LUDI": "Droite", "LUDR": "Droite",
    # Extrême droite
    "LDSV": "Extrême droite", "LEXD": "Extrême droite", "LRN": "Extrême droite",
    "LUXD": "Extrême droite",
    # Divers
    "LDIV": "Divers", "LREG": "Divers",
    # 2020-only codes
    "LNC": "Non classé", "LREM": "Centre", "LRDG": "Gauche",
}


def main():
    con = duckdb.connect(DB_PATH, read_only=True)

    # --- Export candidats.json ---
    rows = con.execute("""
        SELECT code_insee, nom_ville, code_departement, departement,
               prenom, nom, genre, code_nuance, nuance_politique, nom_liste,
               num_panneau, pdf_id, has_profession_de_foi, is_sortant,
               nuance_sortant_2020
        FROM candidats_enrichis
        ORDER BY code_insee, num_panneau
    """).fetchall()

    communes = {}
    for (code_insee, nom_ville, code_dep, dep_nom,
         prenom, nom, genre, code_nuance, nuance_politique, nom_liste,
         num_panneau, pdf_id, has_pf, is_sortant, nuance_2020) in rows:

        if code_insee not in communes:
            communes[code_insee] = {
                "n": nom_ville,
                "dep": code_dep,
                "dep_nom": dep_nom,
                "nb": 0,
                "listes": [],
            }

        candidat = {
            "prenom": prenom,
            "nom": nom,
            "genre": genre,
            "nuance": code_nuance,
            "nuance_label": nuance_politique,
            "famille": NUANCE_TO_FAMILLE.get(code_nuance) if code_nuance else None,
            "nom_liste": nom_liste,
            "panneau": num_panneau,
            "pdf_id": pdf_id,
            "has_pf": bool(has_pf),
            "is_sortant": bool(is_sortant),
        }

        if is_sortant and nuance_2020:
            candidat["nuance_2020"] = nuance_2020
            candidat["famille_2020"] = NUANCE_TO_FAMILLE.get(nuance_2020)

        communes[code_insee]["listes"].append(candidat)

    # Pre-compute list counts
    for commune in communes.values():
        commune["nb"] = len(commune["listes"])

    with open(CANDIDATS_JSON, "w", encoding="utf-8") as f:
        json.dump(communes, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Exported {len(communes)} communes to {CANDIDATS_JSON}")
    total_candidats = sum(c["nb"] for c in communes.values())
    print(f"  Total candidates: {total_candidats}")

    # --- Export professions_de_foi.json ---
    pf_rows = con.execute("""
        SELECT pdf_id, texte
        FROM professions_de_foi
        WHERE nb_chars > 0
    """).fetchall()

    professions = {pdf_id: texte for pdf_id, texte in pf_rows}

    with open(PROFESSIONS_JSON, "w", encoding="utf-8") as f:
        json.dump(professions, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Exported {len(professions)} professions de foi to {PROFESSIONS_JSON}")

    con.close()


if __name__ == "__main__":
    main()
