"""
Extraction du texte des professions de foi (PDF → texte).
Stocke le résultat dans DuckDB pour requêtes SQL, recherche full-text, etc.
"""

import sys
from pathlib import Path

import duckdb
import fitz  # PyMuPDF
from tqdm import tqdm

DATA_DIR = Path(__file__).parent / "data"
PDF_DIR = DATA_DIR / "pdfs"
DB_PATH = DATA_DIR / "elections.duckdb"


def extract_text_from_pdf(pdf_path: Path) -> str:
    try:
        doc = fitz.open(pdf_path)
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        return text.strip()
    except Exception as e:
        print(f"⚠️  Erreur sur {pdf_path.name}: {e}", file=sys.stderr)
        return ""


def main():
    if not PDF_DIR.exists():
        print("❌ Pas de dossier PDFs. Lance d'abord scrape.py")
        sys.exit(1)

    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    print(f"📝 Extraction de texte pour {len(pdfs)} PDFs...")

    records = []
    for pdf_path in tqdm(pdfs, desc="   Extraction"):
        text = extract_text_from_pdf(pdf_path)
        pdf_id = pdf_path.stem
        records.append({"pdf_id": pdf_id, "texte": text, "nb_chars": len(text)})

    # Store in DuckDB
    con = duckdb.connect(str(DB_PATH))
    con.execute("DROP TABLE IF EXISTS professions_de_foi")
    con.execute("""
        CREATE TABLE professions_de_foi (
            pdf_id VARCHAR PRIMARY KEY,
            texte VARCHAR,
            nb_chars INTEGER
        )
    """)
    con.executemany(
        "INSERT INTO professions_de_foi VALUES (?, ?, ?)",
        [(r["pdf_id"], r["texte"], r["nb_chars"]) for r in records],
    )

    # Create a joined view for easy querying
    con.execute("DROP VIEW IF EXISTS candidats_complet")
    con.execute("""
        CREATE VIEW candidats_complet AS
        SELECT
            c.*,
            p.texte AS profession_de_foi_texte,
            p.nb_chars AS profession_de_foi_chars
        FROM candidats c
        LEFT JOIN professions_de_foi p ON c.pdf_id = p.pdf_id
    """)

    total = con.execute("SELECT COUNT(*) FROM professions_de_foi").fetchone()[0]
    with_text = con.execute("SELECT COUNT(*) FROM professions_de_foi WHERE nb_chars > 0").fetchone()[0]
    con.close()

    print(f"\n✅ Extraction terminée!")
    print(f"   → {with_text}/{total} PDFs avec du texte exploitable")
    print(f"   → Vue 'candidats_complet' créée dans DuckDB pour requêtes jointes")


if __name__ == "__main__":
    main()
