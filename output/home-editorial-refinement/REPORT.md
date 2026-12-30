# Homepage editorial refinement

Reference: NEXORA section hierarchy and image/copy balance, with NESTORA warmth, adapted to KENT's existing brown, latte, caramel and gold palette.

Changes: borderless product cards; consistent 8px card corners and existing near-square CTA corners; smaller category frames; section headings and view-all actions aligned on desktop; consistent full-width section spacing in both themes; distinct warm light and walnut dark backgrounds. Mobile set action now occupies its single available column.

Preserved: source photos, text, icons, hero, benefit strip, product color selection and detail destinations. This revision edits only two CSS files. No backend or database changes.

Verification: 135 tests passed; TypeScript and production build passed. Browser checked Arabic/English, light/dark, widths 320, 390, 768, 1024, 1440, 1920: no horizontal overflow or page errors; swatches changed images in place. Local QA serves unavailable remote images using their identical local original files; it does not verify remote asset availability. Actual browser screenshots included in this folder.
