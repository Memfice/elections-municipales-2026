"""
OCR des PDFs scannés via Claude Vision (Haiku).
Traite uniquement les PDFs où PyMuPDF n'a pas pu extraire de texte.
"""

import asyncio
import base64
import sys
from pathlib import Path

import anthropic
import duckdb
import fitz  # PyMuPDF
from tqdm import tqdm

DATA_DIR = Path(__file__).parent / "data"
PDF_DIR = DATA_DIR / "pdfs"
DB_PATH = DATA_DIR / "elections.duckdb"

MODEL = "claude-haiku-4-5-20251001"
MAX_CONCURRENT = 8


def pdf_pages_to_images(pdf_path: Path, max_bytes: int = 4_500_000) -> list[str]:
    """Convertit chaque page d'un PDF en image PNG base64."""
    doc = fitz.open(pdf_path)
    images = []
    for page in doc:
        for dpi in (150, 100, 72):
            pix = page.get_pixmap(dpi=dpi)
            png_bytes = pix.tobytes("png")
            if len(png_bytes) <= max_bytes:
                break
        images.append(base64.standard_b64encode(png_bytes).decode())
    doc.close()
    return images


async def ocr_pdf(
    client: anthropic.AsyncAnthropic, pdf_id: str, sem: asyncio.Semaphore
) -> tuple[str, str]:
    pdf_path = PDF_DIR / f"{pdf_id}.pdf"
    if not pdf_path.exists():
        return pdf_id, ""

    async with sem:
        # Conversion image dans un thread pour ne pas bloquer l'event loop
        try:
            images_b64 = await asyncio.to_thread(pdf_pages_to_images, pdf_path)
        except Exception as e:
            print(f"⚠️  Conversion {pdf_id}: {e}", file=sys.stderr)
            return pdf_id, ""

        content = []
        for img_b64 in images_b64:
            content.append({
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": img_b64},
            })
        content.append({
            "type": "text",
            "text": "Extrais tout le texte visible de cette profession de foi électorale. Retourne uniquement le texte brut, sans commentaire ni formatage markdown.",
        })

        for attempt in range(3):
            try:
                resp = await client.messages.create(
                    model=MODEL,
                    max_tokens=4096,
                    messages=[{"role": "user", "content": content}],
                )
                return pdf_id, resp.content[0].text
            except anthropic.RateLimitError:
                await asyncio.sleep(5 * (attempt + 1))
            except Exception as e:
                if attempt == 2:
                    print(f"⚠️  API {pdf_id}: {e}", file=sys.stderr)
                    return pdf_id, ""
                await asyncio.sleep(2)

    return pdf_id, ""


async def main():
    con = duckdb.connect(str(DB_PATH))
    try:
        no_text = con.execute(
            "SELECT pdf_id FROM professions_de_foi WHERE nb_chars = 0"
        ).fetchall()
    except Exception:
        print("❌ Lance d'abord extract.py")
        sys.exit(1)

    pdf_ids = [r[0] for r in no_text]
    con.close()  # Libérer le lock pendant le traitement

    print(f"🔍 {len(pdf_ids)} PDFs scannés à traiter avec Claude Vision (Haiku)")

    client = anthropic.AsyncAnthropic()
    sem = asyncio.Semaphore(MAX_CONCURRENT)

    results = []
    tasks = [ocr_pdf(client, pid, sem) for pid in pdf_ids]

    for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="   OCR"):
        pdf_id, text = await coro
        results.append((pdf_id, text, len(text)))

    # Mettre à jour DuckDB
    print("💾 Mise à jour de DuckDB...")
    con = duckdb.connect(str(DB_PATH))
    updated = 0
    for pdf_id, text, nb_chars in results:
        if nb_chars > 0:
            con.execute(
                "UPDATE professions_de_foi SET texte = ?, nb_chars = ? WHERE pdf_id = ?",
                [text, nb_chars, pdf_id],
            )
            updated += 1

    total_with_text = con.execute(
        "SELECT COUNT(*) FROM professions_de_foi WHERE nb_chars > 0"
    ).fetchone()[0]
    con.close()

    print(f"\n✅ OCR terminé!")
    print(f"   → {updated}/{len(pdf_ids)} PDFs scannés avec texte extrait")
    print(f"   → Total PDFs avec texte exploitable: {total_with_text}/2415")


if __name__ == "__main__":
    asyncio.run(main())
