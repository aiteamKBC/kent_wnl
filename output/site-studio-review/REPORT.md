# Shared product studio backgrounds

**Background rollout implemented; overall visual consistency remains PARTIAL for opaque photographs.** The user clarified that only product cards/images should change, not page backgrounds.

The homepage champagne and bronze palettes now live in `product-studio-theme.css`, imported globally. Homepage media uses the same shared tokens. Existing product wrappers cover set cards, catalogue/product grids, product galleries and thumbnails, collection images, office-setup cards, cart/drawer/checkout media and order thumbnails. No page canvas, layout dimensions, grid counts, prices, routing or business logic was changed.

Crystal scenes and engraved photo previews retain their dedicated backgrounds. The image areas follow the existing theme state/persistence; no additional provider or API fetch was added.

Nine already-reviewed transparent derivatives are now reused by the shared `CatalogImage` renderer across pages. Unknown identities retain their original files. Prepared engraving previews take priority over derivative selection. A derivative failure restores the original source/srcset once, with no retry loop. The homepage's existing fallback explicitly skips shared resolution to avoid a second retry.

The old `multiply` blend was tinting photographs against the dark background. Product-media images now use normal blending. Trimmed derivatives use centered contain framing without the old full-canvas zoom; outer card dimensions remain unchanged.

## Important remaining limitation

Some catalogue photographs outside the nine reviewed identities have white backgrounds embedded in their source files. These still show their original white photographic canvas; CSS cannot safely remove it. The rollout does not claim that every product photograph has been cut out. Examples appear in the actual screenshots, including Trust black on the sets page. No new unreviewed image mask or destructive pixel deletion was applied in this task.

## Files

- New: `frontend/src/styles/product-studio-theme.css`.
- Updated: `frontend/src/main.tsx`, `frontend/src/styles/home-studio.css`.
- Updated: `frontend/src/components/product/CatalogImage.tsx`, `SetRowCard.tsx`.
- Updated: `frontend/src/components/home/ShopSetCard.tsx`, `HomeStudioImage.tsx`.
- Updated: `frontend/src/pages/OfficeSetupPage.tsx` (presentation marker only).
- Updated: `frontend/src/lib/homeStudioImages.ts` (scope comment only).
- Evidence: `output/site-studio-review/`.

No new assets/packages, original image changes, database writes, deployment, commit or push. Existing unrelated edits were preserved.

## Validation

- Production build / TypeScript and all 125 existing tests passed.
- Lint: zero errors; two pre-existing Fast Refresh warnings.
- Seven real routes checked at desktop/mobile in both themes: sets, products, product detail, catalogue, office setup, crystal and personalization.
- Additional isolated browser-only cart/checkout fixture checked both themes; no order submission or real transaction.
- All 15 representative shared wrapper selectors tested in both themes; crystal-containing tiles excluded.
- Before/after comparison: no changed media dimensions, new page exceptions, horizontal overflow or changed crystal/personalization backgrounds in the sampled views. Reviewed derivatives use normal blending, contain fit and no transforms.
- See `comparison.json`, `after.json`, `commerce.json`, `selector-checks.json`, `build.log`, and `lint.log`.

Browser screenshots use the running app. Where external photo access was unreliable, matching existing local originals were served inside the test context only. Production URLs and storage were untouched. This is not a production CDN/performance certification; field LCP/CLS/INP was not measured.

[View screenshot gallery](screenshots.html).

## Revert this rollout only

Remove the new global stylesheet/import and restore the two previous homepage studio token definitions. Revert only this task's small additions in `CatalogImage`, the homepage fallback opt-out, the two card renderer substitutions and the office image marker. Preserve the earlier homepage assets/styles and all unrelated user changes. Do not reset the working tree.
