# Homepage product presentation — round 2

**PASS for the requested local visual checks.** This supersedes the earlier PARTIAL delivery: all nine current source photographs are now transparent in the three targeted homepage sections (12 placements). No unresolved white photographic backgrounds remain in those placements.

## Changes

- Added reviewed transparent versions of Velora brown, Lilac brown, and Dopa black sets. Removed exterior white ground and the genuine background pockets between components. Preserved real white paper, tissue, lettering and the reflective nameplate rim.
- Trimmed empty photographic canvas from all nine derivatives, with a symmetric margin around the complete subject and its contact shadow. Source files remain unchanged; product proportions are not stretched.
- Centered the trimmed products with `object-fit: contain`, `object-position: center`, 7% image-area padding, and no legacy zoom/translation. Cleared the legacy image max-height that displaced complementary products upwards.
- Set desktop set-image areas to 4:3 instead of square. Kept the existing responsive column counts and the user's current 1200px grid width. Category tiles also use a centered 1200px maximum width. Complementary image columns are capped at 144px on desktop; mobile thumbnails range from 110px to 132px.
- Preserved the existing light champagne / dark bronze studio backgrounds, card information, prices, buttons, links, and finish behavior. No overlays or blend modes tint the products.

Measured examples (same dimensions in light/dark):

| Viewport | Set card | Complementary card |
| --- | --- | --- |
| 1440px | 387 × 437px | 387 × 178px |
| 390px | 326 × 164px | 358 × 143px |

Different product silhouettes occupy different heights naturally; they share a centered, bounded frame with comfortable margins rather than being stretched to a common silhouette.

## Files changed in this round

- `frontend/src/components/home/HomeSetCard.tsx`: use the homepage-only derivative renderer, preserving the original source as fallback.
- `frontend/src/lib/homeStudioImages.ts`: add the three exact set identities.
- `frontend/src/styles/home-studio.css`: scoped centering and medium card sizing.
- `frontend/src/assets/home-studio/`: nine reviewed WebP files, six refreshed and three added.
- `scripts/prepare_home_studio.py`: apply symmetric framing to the individual pieces.
- `scripts/prepare_home_sets.py`: new local set-background masks with reviewed background seeds and protected reflective/white subject details.
- `scripts/home_studio_frame.py`: shared offline subject framing.
- Review documents and evidence under `output/home-studio-review/round2/`.

The user's existing changes in `home-final.css`, shared product styles, backend files, and other working-tree files were not overwritten. No database, product data, original image, environment, production storage or deployment changes. No commit/push.

## Image inventory

Nine distinct source JPGs inspected; none originally transparent; nine transparent WebPs now used; zero unresolved current images. Their names are source identities under `products/reference-20261227/`, with `.jpg` replaced by `.webp` in `frontend/src/assets/home-studio/`:

| Identity | Subject |
| --- | --- |
| `8b28eaa0fdb65686fd918aebd88522e6` | Velora brown set |
| `640aee4bdb40f0e59a52f6d4ceb2f7b1` | Lilac brown set |
| `3072dd51fb6c86f088e223ec7738f8a1` | Dopa black set |
| `5d87488c2ace193e066b57b0c0e196fb` | Desk pad |
| `0d7ba3cd28da1e4d402d7c1e67a35517` | Name holder |
| `c61678f63b3de5f49e66c9c8e0022482` | Pen cup |
| `3d110f43dc2d2a9cf88d84b6a304b59e` | Two-tier tray |
| `da78609842e3408d064ee967aa136399` | Tissue box |
| `b8afd86e1509a8b39b17a27c3d76f13c` | Phone holder |

All output corner alpha values are zero. All solid-subject bounds remain inset from image edges. See `asset-integrity.json` for dimensions, margins and sizes. Nine files total 1,176,064 bytes; reused photos are not duplicated per card or theme. Existing exact-key fallback remains for unknown future uploads and failed image loads.

## Verification

- Production build and TypeScript: PASS.
- Existing tests: 125 passed, zero failures.
- Lint: zero errors; the same two unrelated Fast Refresh warnings.
- Chromium: 18 viewport/theme combinations — 320, 375, 390, 430, 768, 1024, 1280, 1440 and 1920px in both themes. All 12 targeted image placements loaded their derivatives, use `contain`, remain centered, and have no transforms. No horizontal overflow or page exceptions.
- Repeated theme switching and persistence: PASS, zero API requests during toggles.
- Finish selection, product links, hover visibility, and forced derivative-error fallback: PASS. No order or transaction was submitted.
- Visually inspected actual desktop section screenshots and mobile set presentation. The unchanged crystal section is included in the gallery.
- Git whitespace/diff checks: PASS.

## Evidence and limitations

[Open the screenshot gallery](screenshots.html). It includes full desktop/mobile views and the four section close-ups in both themes. `final.json` contains layout/loading checks; `interaction.json` contains interaction checks. Build/lint output is retained alongside them.

External image access was unreliable, so protected external images and fallback originals were served from their matching existing local files in the browser test context only. The nine new product derivatives load from the actual app. This is a real rendered page, not a mockup; no production URL/configuration was changed.

No field performance or representative production-network LCP/CLS/INP measurement is claimed. The new assets add payload versus smaller CDN renditions, but have no runtime image processing or extra product/API fetches. Protected promotional, hero, customization, crystal, and other unrelated photography remains outside this targeted change. White materials belonging to products remain accurate.

## Reverting only this round

Restore `HomeSetCard`'s original `img` and remove its new import/source prop; remove the three set mapping entries/imports; remove the new framing/sizing block at the end of `home-studio.css`. Regenerate the six previous untrimmed derivatives only if reverting the centering too. Remove only the new set derivatives and this round's processing/review files. Do not reset the working tree or restore the user's independently modified shared styles. The earlier report documents rollback of the first round.
