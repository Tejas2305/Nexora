# Nexora storefront (React + Vite)

The web front end for the anticipatory commerce agent. It is not a mock-up: every word typed or spoken goes to the live Python agent through `/api`, and the Test Lab and Benchmark tabs run real requests and real benchmark jobs. The Python server (`python -m app.server` in the project root) serves the built site from `dist/` and the API on the same port.

## Commands

Run from this folder (`web/`).

- `npm install`, once.
- `npm run dev` starts the dev server on http://localhost:5173 and proxies `/api` to the Python server on port 8000, so start that first.
- `npm run build` regenerates the product data from `../catalogue.csv`, validates it, and builds to `dist/`. The Python server serves `dist/`, so rebuild after any change here.
- `npm test` runs the catalogue, image-mapping and pagination checks.
- `npm run validate` regenerates and validates the product data without building.

## Source of truth

`../catalogue.csv` is the only product source. `scripts/catalogue.mjs` parses it and builds `src/data/catalogue.json`, `src/data/categories.json` and the manifests in `public/data/`. There is no second copy of the CSV. Each product's image is chosen from its own brand, title, category and colour, and from nothing else; a test checks this for all 1,074 rows. A product with no matching photo gets the neutral placeholder `public/assets/catalogue-fallback.webp`, and the build fails on duplicate ids or missing files.

There are 18 brands, 16 categories, 16 colours and 416 title and colour models. Each size of a model reuses the same image.

**About the photos.** They are representative AI-generated category photographs, colour-matched to each model, not photos of the exact fictional products. The quick-view dialog says so. Provenance is in `public/data/photo-provenance.json` and `public/data/asset-sources.json`.

## What the tabs do

- **Shop.** Typing or speaking sends the words to `/api/run`. The page shows the request word by word with each word tagged by what it set, plus corrections, "A or B" choices, exclusions, the candidate count and the product picked. A search opens a separate results page. Category and filter controls replace the current search instead of stacking on it. The cart is kept in `sessionStorage` and nothing is charged.
- **Test Lab.** A request console with ground truth and fault injection, the scenarios from `/api/scenarios`, a check that each reaches its ground truth, a replay with a per-word trace, and the request's score with the formula.
- **Benchmark.** Starts a job with `/api/bench/start` and polls `/api/bench/status`. The numbers are the ones `evaluate.py` prints.

Speech uses the browser's `SpeechRecognition` (Chrome or Edge, and it needs internet because the browser sends audio to its speech service). Opera shows a notice instead.

## Files

```
src/App.tsx          the storefront, Test Lab and the agent panel
src/Benchmark.tsx    the Benchmark tab
src/api.ts           typed client for the Python API
src/components/      CatalogueImage (image with one retry to the fallback)
scripts/             catalogue build and its tests
public/              product photos, icons, data manifests
dist/                the build the Python server serves (committed)
```
