# Catalogue book viewer — implementation record

## Changed in this task

- `frontend/src/components/product/PdfCatalogueBook.tsx`: keeps the existing catalogue API and page images; integrates physical paper layers and segmented turns, protects taps after swipes, preserves reading position when switching layouts, and uses each source page's natural ratio.
- `frontend/src/styles/pdf-book.css`: front-facing book, independent SVG-shaped paper backings, eight offset ivory sheets on each side, thin matte brown cover, narrow translucent gutter shadows, responsive sizing and CSS hinge animations.
- `frontend/src/components/product/BookTurningLeaf.tsx`: new lightweight eight-segment leaf. Both faces use the existing decoded catalogue images. Nested hinges bend during the turn and settle flat in 740 ms. No animation loop runs when idle.
- `frontend/src/lib/bookTurn.ts`: explicit RTL face selection and swipe classification, with shared duration and segment count.
- `frontend/tests/book-turn.test.mjs`: regression coverage for forward/backward faces, odd final pages, single-page return and rejection of vertical scrolling.

Pre-existing image-cache files and tests are retained. Copies of the two viewer files as they existed at the start of this task are saved beside this report. Other pre-existing workspace edits were not reverted.

## Preserved

- Original PDF, backend, database, APIs, catalogue content, product data and homepage banner are untouched.
- The existing renderer uses API-provided page images, not a browser PDF parser. The implementation continues to use those same images; it does not generate replacement artwork or change their files or resolution.
- Preview images retain their natural aspect ratio and `object-fit: contain`. SVG masks apply to decorative backing sheets only. Printed content is not masked or cropped.
- Original-resolution page images remain available in the existing reading dialog.
- Page selector, keyboard navigation, touch navigation, transcript and shop link remain.
- Right page 1 / left page 2; clicking left advances, clicking right returns. The last odd page does not add a navigable extra spread.
- The viewer stays single-page below the existing 760 px breakpoint; surrounding theme controls still use the site's theme. Paper and source images keep their colors.
- No new runtime dependencies, deployment, or data migration.

## Validation actually performed

- TypeScript: passed (`typecheck.log`).
- ESLint on the changed viewer modules and retained cache module: passed with no warnings (`lint.log`).
- Catalogue regression tests: 10/10 passed (navigation, image cache and leaf/swipe tests).
- Full frontend suite: 145 passed, 3 failed out of 148. The failures are the pre-existing engraving-font count/import/server-identifier checks (`tests.log`).
- Vite production compilation: passed (`build.log`). Existing large-bundle/dynamic-import warnings remain.
- `git diff --check`: passed; Git reports only its existing CRLF/LF normalization notices.

## Visual verification limitation

The browser inventory returned `The browser access host is unavailable`. No rendered desktop/mobile or before/after screenshots could be captured in this session. Pixel-level matching, frame-rate measurements, console checks, actual touch behavior and screenshot comparisons are **not verified**. No static mockup has been substituted for a screenshot.

The current viewer had a reading enlargement dialog, not a separate native fullscreen control. That dialog is retained; this task does not claim to have tested a native fullscreen feature. PDF-embedded links/text selection are not provided by the existing image-based renderer.

Final visual acceptance should inspect the real `/ar/catalogue` route at desktop and mobile widths in both themes, including a mid-turn frame, next/previous boundaries, zoom, resize during a turn, a fast swipe followed by a tap, and a slow connection. The segmented leaf approximates flexible paper; it is not a full physical simulation.
