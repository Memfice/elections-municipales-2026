# Carte Elections Municipales 2026 — Design Spec

## Overview

Interactive map of French 2026 municipal elections, forked from `carte-politique`. Visualizes candidate data, political affiliations, incumbent status, and profession de foi text across ~35k communes. Internal analysis tool (no public-facing UX requirements).

**Tech stack:** Single-file HTML, Leaflet.js + TopoJSON, vanilla JS, dark theme. No build system.

**Data source:** DuckDB database (`elections.duckdb`) built by the existing Python pipeline (scrape → extract → OCR → build_db → add_sortants). Primary query source: `candidats_enrichis` view (joins candidatures_officielles + candidats + professions_de_foi + sortants).

**Data coverage:**
- 34,836 communes with candidate data (49,908 têtes de liste total)
- 22,319 incumbents identified
- ~1,169 communes with exploitable profession de foi text (~3.4% of communes)
- Professions de foi coverage is limited to communes >2,500 hab served by programme-candidats.interieur.gouv.fr

## Nuance-to-Family Mapping

All coloring by political family uses this mapping. Extends carte-politique's `NUANCE_TO_FAMILLE` with 2026-specific codes. Note: LUDI is reclassified from "Divers" (carte-politique) to "Droite" (UDI is center-right).

```
Gauche:     LCOM, LDVG, LECO, LEXG, LFI, LSOC, LUG, LVEC
Centre:     LDVC, LHOR, LMDM, LREN, LUC
Droite:     LDVD, LLR, LREC, LUD, LUDI, LUDR
Extr. dr.:  LDSV, LEXD, LRN, LUXD
Divers:     LDIV, LREG
```

Colors: Gauche #E2001A, Centre #FFB300, Droite #0056A6, Extrême droite #0D1B4A, Divers #9E9E9E, Non classé #CCCCCC.

### 2020↔2026 nuance comparison

The 2020 and 2026 code systems differ (e.g. LREM→LREN, LNC has no 2026 equivalent). **Mode 2 (Sortants) compares at the family level, not the raw code level.** Both 2020 and 2026 nuances are mapped to families using the table above, plus these 2020-only codes:

```
LNC  → Non classé (communes <1000 hab in 2020)
LREM → Centre
LRDG → Gauche
```

## Modes

### Mode 1 — Politique 2026 (default)

Color each commune by political family of the leading list.

- **Coloring logic:** Use incumbent's nuance if one exists; otherwise use first list by panel number (no vote results available). The raw nuance code is mapped to a political family via the mapping above.
- **Palette:** Per political family (see mapping section).
- **Communes without nuance code (~31,500 communes, 90%):** Nuances are only assigned by prefectures for communes above ~3,500 habitants. Communes with candidate data but no nuance code are shown in Non classé (#CCCCCC), same as carte-politique. This is the expected dominant color on the map.
- **Filters:** Pill buttons per political family to show/hide. "Non classé" pill included to toggle these communes.
- **No data:** Communes not in the elections DB at all (no candidate data) shown in dark gray (#1a1a2e), visually distinct from Non classé.

### Mode 2 — Sortants

Focus on incumbents seeking re-election and political shift 2020→2026.

- **Colors:**
  - Green: incumbent running again, same political family confirmed
  - Light green (#81c784): incumbent running again, family comparison impossible (one or both nuances missing) — this applies to ~93% of sortants since nuance codes are only available for communes >3,500 hab
  - Orange: incumbent running again, different political family 2020→2026
  - Red: no incumbent running (open seat)
  - Gray: no data
- **Comparison is at the family level** (see nuance mapping section) to avoid false positives from code system changes. When either the 2020 or 2026 nuance is NULL, the comparison is not performed and the commune is shown in light green (sortant present but shift unknown).
- **Filters:** Checkboxes — "sortant uniquement", "commune ouverte uniquement", "changement de nuance", "nuance connue uniquement" (filters to only communes where family comparison is possible)

### Mode 3 — Thématique (professions de foi)

Heatmap based on keyword/theme frequency in profession de foi text.

- **Coverage caveat:** Only ~1,169 communes (3.4%) have text data. The vast majority of the map will be gray. This mode is most useful when zoomed into urban areas where coverage is higher.
- **Colors:** Gradient cold blue (0 mentions) → yellow → red (high density).
- **No profession de foi:** Gray hatched.
- **Interface:** Free-text search field + predefined theme pills.
- **Predefined themes:** écologie, sécurité, fiscalité, transport, logement, emploi, éducation, santé — each backed by a keyword dictionary.
- **Computation:** Client-side search over loaded text data when user types/selects a theme.

### Mode 4 — Compétitivité

Heatmap by number of competing lists per commune.

- **Colors:** 1 list = cold blue, 2-3 = yellow, 4-5 = orange, 6+ = bright red.
- **Filter:** Slider for minimum number of lists.
- **No data:** Gray.

### Mode 5 — Couverture

Data quality diagnostic: does the commune have exploitable profession de foi text?

- **Colors:**
  - Green: text extracted successfully
  - Orange: PDF present but no text (scanned/failed OCR)
  - Red: no PDF available
  - Gray: commune not in elections DB
- **No filters needed.** Simple diagnostic view.

## Detail Panel

Right-side sliding panel (400px), opens on commune click.

### Header
- Commune name, INSEE code, département
- Badge: "Sortant: Prénom Nom (nuance 2020)" if identified

### Candidates Table
- All têtes de liste for the commune
- Columns: N° panneau | Prénom Nom | Genre | Nuance | Nom de liste | PDF link
- PDF link opens `data/pdfs/{pdf_id}.pdf` in new tab
- Incumbent row highlighted (colored background)

### Profession de Foi
- Text of selected candidate's profession de foi (first candidate by default)
- Truncated to 500 chars with "voir tout" expand button
- Fallback messages: "PDF scanné — pas de texte exploitable" or "Pas de profession de foi"

### Commune Stats
- Number of competing lists
- 2020 incumbent nuance vs 2026 nuances present (visual summary)

## Data Pipeline

Single Python script (`export_json.py`) reads from the `candidats_enrichis` view in `elections.duckdb` and produces 2 JSON data files. A third file (`themes.json`) is static configuration, hand-maintained.

### `candidats.json` (keyed by INSEE code)

```json
{
  "01004": {
    "n": "Ambérieu-en-Bugey",
    "dep": "01",
    "dep_nom": "Ain",
    "nb": 3,
    "listes": [
      {
        "prenom": "Jean",
        "nom": "DUPONT",
        "genre": "Homme",
        "nuance": "LUG",
        "nuance_label": "Liste Union de la Gauche",
        "famille": "Gauche",
        "nom_liste": "Ensemble pour Ambérieu",
        "panneau": 1,
        "pdf_id": "abc123",
        "has_pf": true,
        "is_sortant": true,
        "nuance_2020": "LDVG",
        "famille_2020": "Gauche"
      }
    ]
  }
}
```

Fields notes:
- `nb`: pre-computed number of lists (for Mode 4 Compétitivité, avoids client-side counting)
- `famille` / `famille_2020`: political family derived from nuance codes using the mapping defined above. Computed in `export_json.py`.
- `nuance_2020` and `famille_2020`: only present on the candidate where `is_sortant` is true. Null/absent on other candidates.

### `professions_de_foi.json` (keyed by pdf_id)

```json
{
  "abc123": "Texte intégral de la profession de foi..."
}
```

Separate file (~10MB). **Loading strategy:** fetched in background after initial page render. Not blocking for modes 1, 2, 4, 5. Required for Mode 3 (Thématique) and detail panel text display. If the user enters Mode 3 or opens a detail panel before loading completes, show a spinner.

### `themes.json` (static configuration, hand-maintained)

```json
{
  "ecologie": ["écologi", "environnement", "climat", "biodiversité", "transition énergétique"],
  "securite": ["sécurité", "police", "délinquance", "vidéo", "tranquillité"],
  "fiscalite": ["impôt", "taxe", "fiscali", "budget", "dette"],
  "transport": ["transport", "mobilité", "vélo", "bus", "stationnement"],
  "logement": ["logement", "habitat", "HLM", "urbanis", "construction"],
  "emploi": ["emploi", "entreprise", "économi", "commerc", "artisan"],
  "education": ["école", "éducat", "scolaire", "périscolaire", "crèche"],
  "sante": ["santé", "médic", "hôpital", "désert médical", "EHPAD"]
}
```

This file is not generated from the database. It can be embedded directly in the HTML/JS or loaded as a separate file.

### `communes-topo.json`

Copied from carte-politique. 13MB TopoJSON, ~35k communes. Unchanged.

## Search & Interactions

### Search Bar
- Autocomplete by commune name (NFD-normalized index built at load time)
- Click result → zoom to commune + open detail panel

### Sidebar (left, 360px)
- 5 mode tabs at top
- Mode-specific filters below (pills, sliders, checkboxes as described per mode)
- Thematic mode: search input + theme pills
- Bottom status bar: contextual stats (e.g., "1 247 / 2 415 communes affichées")

### Hover Tooltip
Content varies by active mode:
- Politique: commune name + leading list nuance
- Sortants: "Sortant: Nom (nuance)" or "Commune ouverte"
- Thématique: commune name + mention count for active search
- Compétitivité: "X listes"
- Couverture: "Texte OK" / "PDF sans texte" / "Pas de PDF"

### URL State
- Pattern: `?mode=X&commune=XXXXX&q=ecologie`
- Mode + filters → `replaceState`
- Commune selection → `pushState`

## Fork Strategy

### Keep from carte-politique
- HTML structure (sidebar + map + detail panel + bottom bar)
- Dark theme CSS
- Leaflet + TopoJSON setup, canvas renderer (`preferCanvas: true`)
- Search system with NFD normalization
- `getStyle()` dispatcher pattern
- URL state management (`readURLState`, `pushState`/`replaceState`)
- Responsive mobile layout
- Hover tooltip system
- Performance patterns (pre-allocated style objects, debounced sliders)

### Remove
- All 4 existing modes (prospection, politique, surveillance, sécurité)
- Scoring engine, peer benchmarks, argumentaire system
- All 7 current JSON data files
- Methodology drawer
- Prospect ranked list

### Replace
- Data loading: 3 JSON files instead of 7
- Detail panel: candidate-focused content
- Legends: per-mode legends matching new color schemes
- Bottom bar: election-specific contextual stats
- Mode tabs: 5 new modes
