# AAGE — Anticipatory Commerce Agent

A responsive, UI-only React + Vite shopping experience. No backend, account, payment service, or ML model is required. Cart state lives in browser session storage.

## Commands

- `pnpm dev` — local development (Figma Make already supervises its preview server).
- `pnpm build` — regenerates and validates the entire catalogue, then builds to `dist/`.
- `pnpm preview` — serves the production build locally.
- `pnpm test` — catalogue coverage, asset mapping, pagination and agent behaviour tests.
- `pnpm validate` — regenerates and validates bundled product data and images.
- `pnpm format` — repository formatter.

Deploy the contents of `dist/` to any static website host. No runtime secrets required.

## Source of truth

`public/data/catalogue.csv` is the supplied, complete 1,074-row catalogue. `scripts/catalogue.mjs` parses quoted CSV, normalizes prices, and rebuilds runtime JSON and manifests against the bundled WebP assets. Replacing the CSV updates the app without retaining stale product cards; new models without mapped photos use the explicit shopping-placeholder image until photography is prepared.

There are 18 brands, 16 categories, 16 colours, 18 size values (including the empty/one-size value), and 416 title/model combinations. Each SKU has its own manifest entry. Shared size variants reuse the same model image. All 416 product assets are WebP; all interface icons and the favicon are PNG. No vector assets or inline vector markup are shipped.

All 16 categories now use AI-generated product photography. Two locally bundled contact sheets provide 28 base photographs: 16 footwear/bag photos and 12 apparel/accessory photos. Cropping and material-colour adaptation produce 416 local WebP model/colour assets, mapped to all 1,074 catalogue rows. The previously ungenerated categories—t-shirts, shirts, jeans, dresses, kurtas, hoodies, jackets, track pants, caps, headphones, watches and wallets—now have photographic imagery, not rasterized illustrations.

These are **representative category photographs, not 416 independently generated photos of exact branded models**. Models in a category can share the same photographic silhouette; colour variants preserve the generated texture while matching the catalogue colour. Size variants reuse the same image. `public/data/asset-sources.json` and `public/data/photo-provenance.json` record source sheets, crop coordinates for the new categories, category/colour assignments, and output paths. Quick view explicitly labels the representative AI-generated imagery. The campaign hero is an AI-generated editorial still life.

To re-prepare the apparel/accessory photos, install Pillow and run `python scripts/prepare-product-photos.py`, followed by `pnpm build`. Python is not required for regular builds or deployment. The current catalogue has full photographic coverage; there is no illustration fallback.

Manifests: `public/data/images.json`, `public/data/categories.json`, `public/data/manifest.json`. The build fails on duplicate product IDs, missing resolved assets (including the fallback), or non-local asset paths.

## Missing-image protection

`public/assets/catalogue-fallback.webp` is a locally bundled, AI-generated ivory shopping bag still life that matches the storefront. It is intentionally category-neutral and is never described as the actual product.

The catalogue builder maps products with missing photo metadata/files to this image and explicitly records `Fallback` in their image status. Category images prefer a valid product photo and otherwise use the same fallback. The data manifest records fallback usage separately; the current supplied catalogue needs zero fallback mappings.

The shared `CatalogueImage` component also handles absent sources and runtime loading failures across product cards, category tiles, search suggestions, collection banners, committed products, quick view and the bag. Failed loads retry once with the local fallback; if that image itself fails, an accessible neutral text state ends the retry chain. Changing the image source resets the component's error state.

## Interactions

Shop provides incremental text parsing, simulated word-by-word replay, category, brand, colour, size and budget filters, corrections, exclusions, unique-match commits, all-SKU load-more access, sorting, quick view, size selection, wishlist UI, cart quantities and removal. Native modal dialogs provide focus containment, Escape dismissal, and restored focus. Animations respect reduced-motion settings.

Test Lab exposes four illustrative scenarios, fault selection and a per-word trace. Faults prevent committing while incomplete. Benchmark is an explicitly labelled visual simulation: dataset sizes and scores are demonstration values, not official evaluation results. The four request previews are illustrative, not a supplied official dev dataset. No official request dataset was attached.

Microphone input uses browser speech recognition when supported and reports unsupported browsers or denied access without fabricating speech. Recognition availability depends on the browser and may use its speech service.

Automated tests cover data and agent logic. Browser interaction, responsive layout, and image decoding checks must be performed in the preview; the Node tests do not claim to substitute for those checks.
