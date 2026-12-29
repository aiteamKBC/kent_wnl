# Product nameplate review

- Read-only inventory: 24 desk sets. All 21 personalizable sets resolve a single actual nameplate component and render successfully; three sets are already marked non-personalizable and were left unchanged. Details in all-sets.json.
- Added reviewed engraving geometry for the new clean walnut nameplate photograph. Original and responsive URLs are supported; unrelated uploads remain unsupported rather than receiving guessed geometry.
- Removed the inherited lifestyle backdrop from product nameplate preview frames. Both themes use the existing neutral product studio background. The real holder and canvas engraving remain unchanged.
- Generic personalization now asks visitors to choose a set instead of showing or attaching the home lifestyle sample. Generic quote requests remain possible without a fabricated preview image.
- Set-detail preview selects the nameplate component, not Leyenda's separate letter holder.
- Verified name/title entry, font selection, lettering size, logo upload, silver plate and black engraving on Joooz, Linora and Leyenda in light/dark. No orders, payments or requests submitted.
- 19 targeted tests pass. TypeScript and targeted ESLint pass. Production build completes with existing bundle-size/dynamic-import warnings.

Files changed for this task: PersonalizationPage.tsx, SetDetail.tsx, nameplateFaces.ts, personalization-preview.css, personalization-page.test.mjs, reference-nameplates.test.mjs. Pre-existing working-tree changes were preserved; no backend/database changes.
