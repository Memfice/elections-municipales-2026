# Carte Elections Municipales 2026 — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an interactive map of French 2026 municipal elections by forking carte-politique's single-file HTML architecture.

**Architecture:** Fork `carte-politique/index.html`, strip existing modes/data, replace with 5 election-specific modes. A Python export script generates JSON from the existing DuckDB database. All 35k commune boundaries displayed via TopoJSON/Leaflet with canvas renderer.

**Tech Stack:** Vanilla JS, Leaflet.js 1.9.4, TopoJSON-client 3.1.0, DuckDB (Python), single-file HTML.

**Spec:** `docs/superpowers/specs/2026-03-12-carte-elections-design.md`

**Security note:** This is an internal tool. All data originates from our own DuckDB (government sources). The codebase uses innerHTML for UI construction following carte-politique's existing pattern. Profession de foi text (only external-ish content) is escaped via `escapeHtml()` before display.

---

## File Structure

| File | Responsibility |
|------|---------------|
| `export_json.py` | New. Reads DuckDB → writes `candidats.json` + `professions_de_foi.json` |
| `data/themes.json` | New. Static keyword dictionaries for thematic search |
| `data/candidats.json` | Generated. All candidates keyed by INSEE code |
| `data/professions_de_foi.json` | Generated. PF text keyed by pdf_id |
| `data/communes-topo.json` | Copied from carte-politique. TopoJSON boundaries |
| `index.html` | Forked from carte-politique. Single-file app (HTML+CSS+JS) |

---

## Chunk 1: Data Pipeline & Project Setup

### Task 1: Initialize git repo and copy base files

**Files:**
- Create: `.gitignore`
- Copy: `../carte-politique/communes-topo.json` → `data/communes-topo.json`
- Copy: `../carte-politique/index.html` → `index.html`

- [ ] **Step 1: Init git, create .gitignore**

```bash
cd /home/hadrien/PROJECTS/work/elections-municipales-2026
git init
```

Write `.gitignore`:
```
.venv/
data/pdfs/
data/elections.duckdb
data/elections.duckdb.wal
data/*.csv
data/*.txt
__pycache__/
*.pyc
```

- [ ] **Step 2: Copy communes-topo.json from carte-politique**

```bash
cp ../carte-politique/communes-topo.json data/communes-topo.json
```

- [ ] **Step 3: Copy index.html as starting point**

```bash
cp ../carte-politique/index.html index.html
```

- [ ] **Step 4: Commit initial fork**

```bash
git add .gitignore index.html data/communes-topo.json requirements.txt scrape.py extract.py ocr_vision.py build_db.py add_sortants.py query_examples.py docs/
git commit -m "feat: initial fork from carte-politique with election pipeline scripts"
```

### Task 2: Write export_json.py and themes.json

**Files:**
- Create: `export_json.py`
- Create: `data/themes.json`

- [ ] **Step 1: Write export_json.py**

Full script that:
1. Defines `NUANCE_TO_FAMILLE` dict covering all 25 codes from 2026 + 3 from 2020 (LNC, LREM, LRDG). Reference: spec lines 21-39.
2. Queries `candidats_enrichis` view, groups by `code_insee`.
3. For each candidate: maps `code_nuance` → `famille`. For sortants: also maps `nuance_sortant_2020` → `famille_2020`.
4. Pre-computes `nb` (list count per commune).
5. Writes `data/candidats.json` (keyed by INSEE code).
6. Queries `professions_de_foi` table for rows with `nb_chars > 0`.
7. Writes `data/professions_de_foi.json` (keyed by pdf_id → text).

The NUANCE_TO_FAMILLE mapping:
```python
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
```

The candidats.json structure per commune:
```json
{
  "n": "Nom ville", "dep": "01", "dep_nom": "Ain", "nb": 3,
  "listes": [{
    "prenom": "X", "nom": "Y", "genre": "Homme",
    "nuance": "LUG", "nuance_label": "...", "famille": "Gauche",
    "nom_liste": "...", "panneau": 1, "pdf_id": "abc", "has_pf": true,
    "is_sortant": true, "nuance_2020": "LDVG", "famille_2020": "Gauche"
  }]
}
```

- [ ] **Step 2: Run export_json.py and verify**

```bash
.venv/bin/python export_json.py
```

Expected: `candidats.json` (~5-8MB, 34,836 communes) and `professions_de_foi.json` (~10MB, ~2,397 entries).

Spot-check:
```bash
.venv/bin/python -c "
import json
c = json.load(open('data/candidats.json'))
print(f'Communes: {len(c)}')
sample = list(c.values())[0]
print(f'Sample: {json.dumps(sample, indent=2, ensure_ascii=False)[:500]}')
pf = json.load(open('data/professions_de_foi.json'))
print(f'Professions de foi: {len(pf)}')
"
```

- [ ] **Step 3: Write data/themes.json**

Static file, 8 themes with keyword lists. See spec lines 170-180.

```json
{
  "ecologie": ["écologi", "environnement", "climat", "biodiversité", "transition énergétique", "développement durable"],
  "securite": ["sécurité", "police", "délinquance", "vidéo", "tranquillité", "prévention"],
  "fiscalite": ["impôt", "taxe", "fiscali", "budget", "dette", "finances"],
  "transport": ["transport", "mobilité", "vélo", "bus", "stationnement", "circulation"],
  "logement": ["logement", "habitat", "HLM", "urbanis", "construction", "rénovation"],
  "emploi": ["emploi", "entreprise", "économi", "commerc", "artisan", "attractivité"],
  "education": ["école", "éducat", "scolaire", "périscolaire", "crèche", "jeunesse"],
  "sante": ["santé", "médic", "hôpital", "désert médical", "EHPAD", "handicap"]
}
```

- [ ] **Step 4: Commit data pipeline**

```bash
git add export_json.py data/themes.json data/candidats.json data/professions_de_foi.json
git commit -m "feat: add export_json.py and generated JSON data files"
```

---

## Chunk 2: Strip index.html to Skeleton

### Task 3: Remove old modes, keep infrastructure

**Files:**
- Modify: `index.html`

Work top-to-bottom through the ~2900-line file. The goal is to remove all carte-politique-specific content while keeping reusable infrastructure.

- [ ] **Step 1: Update HTML head and title**

- Change `<title>` to "Carte Elections Municipales 2026"
- Remove CSS for: `.argumentaire-*`, `.bench-*`, `.peer-*`, `#methodo-*`, `.prospect-*`, `.histogram*`, `.coverage-banner`, `.freshness-*`
- Keep all other CSS (layout, filters, pills, detail panel, tooltip, loading, responsive)

- [ ] **Step 2: Update HTML body**

In `<div id="top-bar">`:
- Replace the 4 mode buttons with:
```html
<button class="mode-btn active" data-mode="politique">Politique</button>
<button class="mode-btn" data-mode="sortants">Sortants</button>
<button class="mode-btn" data-mode="thematique">Thématique</button>
<button class="mode-btn" data-mode="competitivite">Compétitivité</button>
<button class="mode-btn" data-mode="couverture">Couverture</button>
```
- Remove `#btn-methodo` button
- Remove `#methodo-overlay` and `#methodo-drawer` divs

- [ ] **Step 3: Replace data loading in JS**

Remove the 7-file `Promise.all`. Replace with 3-file load + lazy PF load:

```javascript
results = await Promise.all([
  fetchJSON('data/candidats.json'),
  fetchJSON('data/communes-topo.json'),
  fetchJSON('data/themes.json')
]);
var candidats = results[0];
var topoData = results[1];
var themes = results[2];

// Lazy-load professions de foi in background
var pfData = null;
var pfLoading = fetchJSON('data/professions_de_foi.json')
  .then(function(d) { pfData = d; })
  .catch(function(e) { console.warn('PF load failed:', e.message); pfData = {}; });
```

- [ ] **Step 4: Strip old mode JS code**

Remove all functions and variables for old modes:
- Prospection: `prospWeights`, `prospFilters`, `prospScoreCache`, `computeProspScore`, scoring logic, prospect list
- Surveillance: `survFilters`, `SURV_COLORS`, surveillance-specific style/render/detail functions
- Sécurité: `secuFilter`, `secuFilters`, `DELINQ_LABELS`, security-specific functions
- Old politique: old `getStylePolitique` (references `maires` data)
- Benchmarks: `BENCH_LABELS`, `BENCH_ORDER`, `fmtBenchVal`
- Methodology drawer code

Keep:
- `FAMILLES` array (update in next step)
- `STYLE_NO_DATA`, `STYLE_FILTERED`, `STYLE_HIDDEN` pre-allocated styles
- `getThresholdColor()` utility
- URL state functions (update default mode to 'politique')
- Search system (update in Task 10 to use `candidats`)
- `switchMode()` shell, `openDetail()` shell
- GeoJSON layer creation + event handlers
- Debounce utility

- [ ] **Step 5: Add new state variables and FAMILLES**

```javascript
var FAMILLES = [
  { key: 'Gauche',          color: '#E2001A', label: 'Gauche' },
  { key: 'Centre',          color: '#FFB300', label: 'Centre' },
  { key: 'Droite',          color: '#0056A6', label: 'Droite' },
  { key: 'Extrême droite',  color: '#0D1B4A', label: 'Extrême droite' },
  { key: 'Divers',          color: '#9E9E9E', label: 'Divers' },
  { key: 'Non classé',      color: '#CCCCCC', label: 'Non classé' }
];
var FAMILLE_COLOR = {};
FAMILLES.forEach(function(f) { FAMILLE_COLOR[f.key] = f.color; });

var currentMode = 'politique';
var activeFilter = null;
var sortantsFilters = { sortantOnly: false, ouverteOnly: false, changementOnly: false, nuanceConnueOnly: false };
var thematicQuery = null;
var thematicCache = {};
var competMinListes = 1;
```

- [ ] **Step 6: Add escapeHtml utility, placeholder getStyle/getTooltip dispatchers, and wire showInfo**

Write `escapeHtml(s)` utility (does not exist in carte-politique):
```javascript
function escapeHtml(s) {
  var div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}
```

`getStyle(feature)` → dispatches to `getStylePolitique/Sortants/Thematique/Competitivite/Couverture` based on `currentMode`. All stubs return `STYLE_NO_DATA`.

`getTooltip(code)` → dispatches similarly. Stubs return `{ name: c.n, metric: '' }`.

Wire `getTooltip` into the existing hover/`showInfo` function: replace the old mode-specific tooltip logic in the `mouseenter` handler with a call to `getTooltip(code)`, setting `info-name` and `info-metric` from the returned object.

- [ ] **Step 7: Update URL state default to 'politique'**

- `updateURL()`: check against 'politique' instead of 'prospection'
- `readURLState()`: default to 'politique', add `q` param

- [ ] **Step 8: Verify skeleton in browser**

Expected: map loads, all communes gray, 5 tabs visible, search works (after Task 10), no JS errors.

- [ ] **Step 9: Commit skeleton**

```bash
git add index.html
git commit -m "feat: strip carte-politique to skeleton with 5 election mode stubs"
```

---

## Chunk 3: Modes 1 & 2

### Task 4: Implement Mode 1 — Politique 2026

**Files:**
- Modify: `index.html` (JS section)

- [ ] **Step 1: Write helper getLeadingFamille(c)**

Returns famille of the leading candidate. Priority: sortant's famille if exists, else first candidate with a famille by panneau order, else null.

- [ ] **Step 2: Write getStylePolitique**

Uses `getLeadingFamille`. Communes with candidates but no nuance → Non classé (#CCCCCC). Respects `activeFilter`. Pre-allocate `STYLE_NON_CLASSE`.

- [ ] **Step 3: Write getTooltipPolitique**

Returns `{ name: c.n, metric: famille || 'Non classé' }`.

- [ ] **Step 4: Write renderCmdPolitique**

Sidebar: filter pills per famille with counts + "Tous" pill. The pills serve as both filters and legend (each pill shows a color swatch + label + count). Clicking a pill sets `activeFilter`, calls `geoLayer.setStyle(getStyle)`.

- [ ] **Step 5: Wire into switchMode + updateBottomBar**

`switchMode`: call `renderCmdPolitique()` when mode is 'politique'.
`updateBottomBar`: show "N communes avec candidats · M avec nuance politique".

- [ ] **Step 6: Verify in browser, commit**

Expected: ~3,300 colored communes, ~31,500 light gray (Non classé), pills filter correctly.

```bash
git add index.html
git commit -m "feat: implement Mode 1 — Politique 2026"
```

### Task 5: Implement Mode 2 — Sortants

**Files:**
- Modify: `index.html` (JS section)

- [ ] **Step 1: Write helper getSortantInfo(c)**

Returns the sortant candidate object from `c.listes`, or null.

- [ ] **Step 2: Write getStyleSortants**

Color logic:
- No sortant → red `#f44336` (open seat)
- Sortant, both families known, same → green `#4caf50`
- Sortant, both families known, different → orange `#ff9800`
- Sortant, one/both families null → light green `#81c784`
- Respects all 4 `sortantsFilters` checkboxes

- [ ] **Step 3: Write getTooltipSortants**

"Sortant: Prénom Nom (famille)" or "Commune ouverte".

- [ ] **Step 4: Write renderCmdSortants**

Sidebar: 4 checkboxes + color legend (5 entries). Checkbox changes → update `sortantsFilters`, restyle map.

- [ ] **Step 5: Wire into switchMode + updateBottomBar**

Bottom bar: "X sortants · Y changements de famille · Z communes ouvertes".

- [ ] **Step 6: Verify in browser, commit**

Expected: dominant light green (sortant, comparison impossible), some green/orange in larger cities, red for open seats.

```bash
git add index.html
git commit -m "feat: implement Mode 2 — Sortants"
```

---

## Chunk 4: Modes 3, 4 & 5

### Task 6: Implement Mode 3 — Thématique

**Files:**
- Modify: `index.html` (JS section)

- [ ] **Step 1: Write computeThematicHeatmap(query)**

Takes a query string. If it matches a key in `themes`, expands to keyword list. Iterates over all communes, counts keyword occurrences in `pfData` text. Stores results in `thematicCache = { code: count }`.

- [ ] **Step 2: Write getStyleThematique**

Heatmap gradient using `THEMATIC_COLORS` scale (blue→green→yellow→orange→red). Communes with no PF → gray hatched (`dashArray: '2 4'`). Communes with PF but 0 mentions → dark. If no query active → `STYLE_NO_DATA`.

- [ ] **Step 3: Write getTooltipThematique**

"N mention(s)" or "Sélectionnez un thème".

- [ ] **Step 4: Write renderCmdThematique**

Sidebar:
- Text input (debounced 300ms) for free search
- Theme pills from `themes` object keys
- Color legend
- Coverage note: "~1 169 communes avec texte"
- On search/pill click: set `thematicQuery`, await `pfLoading` if needed, call `computeThematicHeatmap`, restyle, update URL with `q` param

- [ ] **Step 5: Wire into switchMode + updateBottomBar**

Bottom bar: "X communes avec mentions · Y mentions totales · Recherche : 'query'".

- [ ] **Step 6: Verify in browser, commit**

Select "ecologie" → expect ~100-200 colored communes, vast majority gray.

```bash
git add index.html
git commit -m "feat: implement Mode 3 — Thématique"
```

### Task 7: Implement Mode 4 — Compétitivité

**Files:**
- Modify: `index.html` (JS section)

- [ ] **Step 1: Write getStyleCompetitivite + tooltip**

Color scale: 1=dark blue, 2-3=yellow, 4-5=orange, 6+=red. Filter by `competMinListes` slider.

- [ ] **Step 2: Write renderCmdCompetitivite**

Sidebar: range slider (1-10) debounced + color legend.

- [ ] **Step 3: Verify in browser, commit**

```bash
git add index.html
git commit -m "feat: implement Mode 4 — Compétitivité"
```

### Task 8: Implement Mode 5 — Couverture

**Files:**
- Modify: `index.html` (JS section)

- [ ] **Step 1: Write getCouvertureStatus(c) + getStyleCouverture + tooltip**

Status: 'text' (green), 'pdf_no_text' (orange), 'no_pdf' (red). Use pre-allocated style objects.

- [ ] **Step 2: Write renderCmdCouverture**

Sidebar: color legend + count per status. No filters.

- [ ] **Step 3: Verify in browser, commit**

```bash
git add index.html
git commit -m "feat: implement Mode 5 — Couverture"
```

---

## Chunk 5: Detail Panel & Final Polish

### Task 9: Implement the Detail Panel

**Files:**
- Modify: `index.html` (CSS + JS)

- [ ] **Step 1: Add CSS for candidates table and PF text**

New classes: `.detail-candidates-table`, `.detail-candidates-table tr.sortant`, `.detail-pf-text`, `.detail-pf-expand`, `.detail-pf-loading`, `.detail-pdf-link`.

- [ ] **Step 2: Write openDetail(code)**

Builds detail panel HTML:
1. **Header:** commune name, INSEE code, département + sortant badge (if exists) with famille color
2. **Candidates table:** all têtes de liste with columns: #, Candidat (with gender symbol), Nuance (with color swatch), Liste, PDF link. Sortant row highlighted.
3. **Profession de foi:** first candidate with PF text. Truncated to 500 chars with expand button. Shows spinner if `pfData` still loading. Fallback messages for no text / no PDF.
4. **Stats:** list count + famille swatches for all families in competition.

All text content from professions de foi is escaped via `escapeHtml()` before insertion (creates a text node then reads innerHTML).

- [ ] **Step 3: Verify in browser**

Click communes with/without sortants, with/without PF text. Verify expand button, PDF links.

- [ ] **Step 4: Commit**

```bash
git add index.html
git commit -m "feat: implement detail panel"
```

### Task 10: Search index, bottom bar, CSS cleanup

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Update search index**

Replace old index built from `maires` with one built from `candidats`:
```javascript
var searchIndex = [];
for (var code in candidats) {
  searchIndex.push({
    code: code,
    name: candidats[code].n,
    norm: candidats[code].n.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(),
    dep: candidats[code].dep_nom
  });
}
searchIndex.sort(function(a, b) { return a.norm.localeCompare(b.norm); });
```

Update search result rendering to show political famille color swatch.

- [ ] **Step 2: Complete updateBottomBar for all 5 modes**

Each mode shows relevant contextual stats.

- [ ] **Step 3: Clean up any remaining unused CSS**

Verify that Task 3 Step 1 already removed `.argumentaire-*`, `.bench-*`, `.peer-*`, `#methodo-*`, `.prospect-*`, `.histogram*`, `.coverage-banner`, `.freshness-*`. Remove any stragglers.

- [ ] **Step 4: Full browser test**

Verify all 5 modes, search, detail panel, URL state (mode/commune/q params), mode switching restyles correctly, no console errors.

- [ ] **Step 5: Final commit**

```bash
git add index.html
git commit -m "feat: complete search, bottom bar, CSS cleanup"
```
