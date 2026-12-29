# Storefront product background review

Implemented exact-photo transparent WebP derivatives for all 540 current reference photographs, covering 221 products. Original photo hashes remain unchanged. Existing nine reviewed homepage derivatives retain priority; the approved olive promo remains intact.

The shared resolver covers original URLs and all responsive rendition URLs, so cards, product details, galleries, albums, catalogue pages, cart and checkout use the same photograph. Nineteen engraving canvases retain original proportions to preserve placement. White paper, tissues and silver product materials are retained.

The approved light/champagne and dark/bronze backgrounds now also cover modal portals, including album stages, thumbnails and zoom views. Existing page/section backgrounds and card dimensions are preserved.

## Verification

- 130 frontend tests passed; TypeScript and production build completed.
- ESLint: no errors; two existing Fast Refresh warnings in ActionGate and Dropdown.
- 478 browser route/theme checks: all 221 product detail routes and 18 shared storefront routes, each in light and dark mode. No unresolved errors, opaque reference-photo URLs, broken derivative images or horizontal overflow.
- All 22 full-set detail routes additionally rechecked after correcting the audit harness's expected heading text.
- Twelve Trust album images exercised in each theme; live cart/checkout images and modal gradients verified.
- All 540 original file hashes unchanged; all 540 derivatives pass background-corner/foreground checks.
- Desktop and mobile screenshots taken from the actual application. The final set and letter-opener captures use live API reads. The large detail sweep uses a read-only snapshot of the current live API; unavailable remote originals are mapped to their identical local files in that QA context only.

No backend/database changes, deployment or order submission were performed for this task. Existing unrelated workspace changes were preserved. Build retains bundle-size and existing static/dynamic import warnings.

## Evidence

- [Dark sets](verified-sets-dark.png)
- [Light sets](verified-sets-light.png)
- [Dark mobile sets](verified-sets-mobile-dark.png)
- [Light mobile sets](verified-sets-mobile-light.png)
- [Dark album](verified-album-dark.png)
- [Light album](verified-album-light.png)
- `final-browser-audit.json`, `interactions.json`, `commerce-check.json`
- `integrity.json`, `alpha-check.json`, `build-final.log`, `lint.log`

Reproducible preparation: `scripts/prepare_catalog_cutouts.py` with `scripts/catalog_cutout_rules.json`; URL manifest generation: `scripts/build_catalog_cutout_manifest.py`. Preparation reads the existing exact source inventory and never overwrites originals.
