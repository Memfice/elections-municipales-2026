"""
Scraper pour les professions de foi des élections municipales 2026.
Source: https://programme-candidats.interieur.gouv.fr

Pipeline:
  1. Récupère la liste des départements
  2. Pour chaque département, récupère la liste des communes (>2500 hab)
  3. Pour chaque commune, récupère la liste des candidats (têtes de liste)
  4. Télécharge les PDFs des professions de foi
  5. Stocke tout dans DuckDB
"""

import asyncio
import json
import os
import sys
from pathlib import Path

import duckdb
import polars as pl
from curl_cffi.requests import AsyncSession
from tqdm import tqdm

BASE_URL = "https://programme-candidats.interieur.gouv.fr/elections-municipales-2026"
DATA_DIR = Path(__file__).parent / "data"
PDF_DIR = DATA_DIR / "pdfs"
DB_PATH = DATA_DIR / "elections.duckdb"

TOUR = 1
MAX_CONCURRENT_JSON = 20
MAX_CONCURRENT_PDF = 10


async def fetch_json(session: AsyncSession, url: str, retries: int = 3) -> dict | None:
    for attempt in range(retries):
        try:
            resp = await session.get(url, timeout=30)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code == 404:
                return None
        except Exception:
            if attempt == retries - 1:
                return None
            await asyncio.sleep(1 * (attempt + 1))
    return None


async def download_pdf(session: AsyncSession, pdf_id: str, sem: asyncio.Semaphore) -> bool:
    pdf_path = PDF_DIR / f"{pdf_id}.pdf"
    if pdf_path.exists() and pdf_path.stat().st_size > 0:
        return True  # already downloaded

    url = f"{BASE_URL}/data-pdf/{pdf_id}.pdf"
    async with sem:
        for attempt in range(3):
            try:
                resp = await session.get(url, timeout=60)
                if resp.status_code == 200:
                    pdf_path.write_bytes(resp.content)
                    return True
                if resp.status_code == 404:
                    return False
            except Exception:
                if attempt == 2:
                    return False
                await asyncio.sleep(1 * (attempt + 1))
    return False


async def scrape_all():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)

    async with AsyncSession(impersonate="chrome") as session:
        # --- Phase 1: Départements ---
        print("📦 Phase 1: Récupération des départements...")
        depts_data = await fetch_json(session, f"{BASE_URL}/data-json/{TOUR}_departements.json")
        if not depts_data:
            print("❌ Impossible de récupérer les départements. Cloudflare bloque?")
            sys.exit(1)

        departements = depts_data["data"]
        print(f"   → {len(departements)} départements trouvés")

        # --- Phase 2: Communes par département ---
        print("🏘️  Phase 2: Récupération des communes...")
        sem_json = asyncio.Semaphore(MAX_CONCURRENT_JSON)
        all_communes = []

        async def fetch_communes_dept(dept):
            async with sem_json:
                url = f"{BASE_URL}/data-json/{TOUR}_communes_dpt_{dept['id']}.json"
                data = await fetch_json(session, url)
                if data:
                    return [
                        {
                            "departement_id": dept["id"],
                            "departement_nom": dept["name"],
                            "commune_id": c["id"],
                            "commune_nom": c["com"],
                        }
                        for c in data["data"]
                    ]
                return []

        tasks = [fetch_communes_dept(d) for d in departements]
        results = []
        for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="   Départements"):
            result = await coro
            results.append(result)

        for r in results:
            all_communes.extend(r)

        print(f"   → {len(all_communes)} communes trouvées")

        # --- Phase 3: Candidats par commune ---
        print("👥 Phase 3: Récupération des candidats...")
        all_candidates = []

        async def fetch_candidats_commune(commune):
            async with sem_json:
                url = f"{BASE_URL}/data-json/{TOUR}_candidats_com_{commune['commune_id']}.json"
                data = await fetch_json(session, url)
                if data:
                    return [
                        {
                            **commune,
                            "candidat": c["candidat"],
                            "num_panneau": c["numPanneau"],
                            "pdf_id": c["pdf"] if c["pdf"] != "0" else None,
                            "has_pdf": c["pdf"] != "0",
                        }
                        for c in data["data"]
                    ]
                return []

        tasks = [fetch_candidats_commune(c) for c in all_communes]
        results = []
        for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="   Communes"):
            result = await coro
            results.append(result)

        for r in results:
            all_candidates.extend(r)

        print(f"   → {len(all_candidates)} candidats (têtes de liste) trouvés")

        # --- Save metadata to DuckDB ---
        print("💾 Sauvegarde des métadonnées dans DuckDB...")
        df = pl.DataFrame(all_candidates)
        con = duckdb.connect(str(DB_PATH))
        con.execute("DROP TABLE IF EXISTS candidats")
        con.execute("""
            CREATE TABLE candidats AS
            SELECT * FROM df
        """)
        pdf_count = con.execute("SELECT COUNT(*) FROM candidats WHERE has_pdf").fetchone()[0]
        con.close()
        print(f"   → {len(all_candidates)} candidats sauvegardés, {pdf_count} avec PDF")

        # Also save as CSV for convenience
        df.write_csv(DATA_DIR / "candidats.csv")
        print(f"   → CSV exporté: {DATA_DIR / 'candidats.csv'}")

        # --- Phase 4: Download PDFs ---
        print(f"📄 Phase 4: Téléchargement des PDFs ({pdf_count} fichiers)...")
        pdf_ids = [c["pdf_id"] for c in all_candidates if c["pdf_id"]]
        sem_pdf = asyncio.Semaphore(MAX_CONCURRENT_PDF)

        tasks = [download_pdf(session, pid, sem_pdf) for pid in pdf_ids]
        success = 0
        for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="   PDFs"):
            if await coro:
                success += 1

        print(f"   → {success}/{len(pdf_ids)} PDFs téléchargés")

    print(f"\n✅ Terminé! Données dans {DATA_DIR}")
    print(f"   - Base DuckDB: {DB_PATH}")
    print(f"   - PDFs: {PDF_DIR}")
    print(f"   - CSV: {DATA_DIR / 'candidats.csv'}")


if __name__ == "__main__":
    asyncio.run(scrape_all())
