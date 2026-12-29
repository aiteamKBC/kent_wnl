> Superseded by [round 2 report](round2/REPORT.md): all three set backgrounds are now removed, and card/subject sizing is updated. The text below records the first delivery.

# KENT homepage studio enhancement — PARTIAL

Implemented locally, 28 December 2026. No commit, push, deployment, database, backend, product record, or original photograph changes.

## Delivered

- Warm ivory `#F7F2EB` and espresso `#1E1816` homepage canvas, using the existing `html[data-theme]` system. The homepage wood pseudo-element is suppressed only on that route; other routes keep their existing texture.
- Champagne / bronze radial studio backgrounds, scoped to the image areas of `sets`, `categories`, and `pieces`. Existing captions, information panels, grids, spacing, prices, controls, and image framing are retained.
- Six high-quality transparent WebP derivatives for the current category photographs, also reused in the three complementary thumbnails. The original source dimensions are retained.
- Exact source-identity matching handles original and rendition URLs; unknown uploads retain their original presentation. A failed derivative falls back once to the existing image renderer and source.
- No new runtime dependency, API request, theme state, image filter, blend workaround, canvas processing, or per-card effect. Existing shared image mappings are untouched.

The referenced `KENT-Full-Preview.zip` and its four background WebPs were unavailable in the workspace/attachments. The explicitly permitted CSS palette fallbacks were used, with no background image downloads.

## Files

Modified:

- `frontend/src/pages/KentHomePage.tsx`: stylesheet import and homepage category/piece renderer only.
- `frontend/src/components/home/HomeItems.tsx`: the admin-configured category branch only.

Added:

- `frontend/src/styles/home-studio.css`
- `frontend/src/components/home/HomeStudioImage.tsx`
- `frontend/src/lib/homeStudioImages.ts`
- `scripts/prepare_home_studio.py`: offline local processing; uses existing QA Python/Pillow/OpenCV/NumPy, never the browser bundle.
- `frontend/src/assets/home-studio/*.webp`: six files listed below.
- `output/home-studio-review/`: screenshots, image review, verification scripts/logs, and this report.

Existing unrelated user changes were preserved, including modified shared asset, product-stage, category, customization, and backend files.

## Image audit

There are 12 current targeted image placements representing 9 distinct original photographs: 3 full sets, 6 categories, and 3 complementary pieces that reuse category sources.

| Outcome | Distinct images |
| --- | ---: |
| Inspected locally and in the rendered page | 9 |
| Already transparent current source files | 0 |
| Embedded background solved by CSS alone | 0 |
| Transparent derivatives shipped | 6 |
| Preserved originals pending careful full-set masks | 3 |
| Originals overwritten/deleted | 0 |

The white rectangles are embedded in the current reference-catalogue JPGs. Existing cutouts map older photograph identities and do not cover these new files. Category CSS also carried a separate legacy studio background, which is removed only within the requested homepage section.

The offline workflow masks neutral background regions connected to the image boundary, refines the immediate edge, and represents neutral contact shadows with transparency. It does not delete all white pixels or process crystal photography. Outputs were reviewed on both light and dark backgrounds. Internal product surfaces, engraving, and white details remain outside the background mask. WebP uses quality 94; total derivative size is 800,800 bytes. See `image-audit.json` for source paths/dimensions and `cutout-review.jpg` for visual inspection.

New assets (in `frontend/src/assets/home-studio/`):

- `5d87488c2ace193e066b57b0c0e196fb.webp` — desk pad.
- `0d7ba3cd28da1e4d402d7c1e67a35517.webp` — name holder.
- `c61678f63b3de5f49e66c9c8e0022482.webp` — pen cup.
- `3d110f43dc2d2a9cf88d84b6a304b59e.webp` — two-tier tray.
- `da78609842e3408d064ee967aa136399.webp` — tissue box.
- `b8afd86e1509a8b39b17a27c3d76f13c.webp` — phone holder.

Unresolved originals, all under `products/reference-20261227/`:

- `8b28eaa0fdb65686fd918aebd88522e6.jpg` — Velora brown full set / original `01 - طقم مكتب فيلورا - بني - 11قطعه/01_Full_Set/full-set.jpg`.
- `640aee4bdb40f0e59a52f6d4ceb2f7b1.jpg` — Lilac brown full set / original `02 - طقم مكتب ليلك - بني- 12 قطعة/01_Full_Set/full-set.jpg`.
- `3072dd51fb6c86f088e223ec7738f8a1.jpg` — Dopa black full set / original `10 - طقم مكتب دوبا 12 قطعة/01_Full_Set/full-set.jpg`.

Full sets need reviewed masks around inter-object gaps, fine metal details, white paper and tissue. Trial set derivatives were rejected and are not shipped. These three photographs retain their original white backgrounds, so the full acceptance criteria are **not met**. Unseen future/admin-selected photos are not claimed as processed.

## Verification

- `npm.cmd run build`: PASS, including TypeScript and 125/125 existing tests.
- `npm.cmd run lint`: PASS, zero errors; two pre-existing Fast Refresh warnings in `ActionGate.tsx` and `Dropdown.tsx`.
- Build warnings: large bundle chunks and the existing mixed static/dynamic `nameplate.ts` import.
- Scoped Git diff / whitespace review: PASS.
- Chromium: 320, 375, 390, 430, 768, 1024, 1280, 1440, 1920 px, both themes; no horizontal overflow and no page JavaScript exceptions. One initial 768px image audit sampled before lazy loading finished; final capture waits for every targeted image.
- Four repeated theme changes: persistence verified after reload; zero API requests during the toggles.
- Product links, available finish selection and image hover visibility checked without transactions.
- Forced derivative failures: all six categories fall back to their original images successfully. The first fault-injection matcher was corrected to block images only, preserving Vite image-import modules.
- No real order, payment, message, or form submission was made.

## Protected sections and limits

No hero, header, navigation, crystal, promotional, customization, catalogue, materials, FAQ, footer, modal, or floating-button components/styles were edited. New image selectors explicitly target the three requested home sections. Shared canvas changes are naturally visible behind sections that were already transparent.

Hero screenshots are pixel-identical before/after in both themes. Protected section backgrounds and dimensions were checked; crystal photograph sources and rendering remain unchanged. Whole crystal-section screenshots differ in the newly exposed page canvas, so they are not claimed pixel-identical. Some initial baseline geometry samples were affected by incomplete lazy images/font settling; they are retained in `comparisons.json`, not reported as a clean universal pixel regression pass.

External image loads were unreliable in the browser environment. For repeatable review, the browser served the matching local original files from the existing asset manifest, and existing public assets, in the test context only. API data was real and read-only; production URLs/configuration were not changed. These are actual rendered website screenshots, not mockups. This does not certify production CDN availability.

No reliable LCP/INP/CLS or representative network benchmark was collected. The new backgrounds add zero asset requests; six derivatives are cached/reused. Their size can exceed the old CDN renditions, so a production performance pass remains outstanding. No unmeasured performance claim is made.

## Screenshots

Open [the screenshot gallery](screenshots.html): four full-home desktop/mobile captures and eight section close-ups (sets, categories, pieces, crystal), in both themes. `before-*.png` retains the baseline; `final-*.png` contains the final captures. See `after.json`, `final.json`, and `interaction.json` for browser observations.

## Revert only this task

Remove the `home-studio.css` and `HomeStudioImage` imports from `KentHomePage.tsx`, restore its two changed image calls to `CatalogImage`, and remove the extra `source` prop added to the complementary image. Restore the category-only branch in `HomeItems.tsx` to its prior `CatalogImage` expression and remove its new import. Then remove only the new component, mapping, stylesheet, six assets, and optional processing/review files listed above. Do not reset the repository or restore shared files with pre-existing user changes.
