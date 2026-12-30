# Arabic luxury typography: baseline and rollback

Scope: one new Arabic-only stylesheet, one stylesheet import in main.tsx, and the kent-marketing-heading class on the existing homepage H1.

To revert only this change, remove the arabic-luxury-type.css import from frontend/src/main.tsx and remove kent-marketing-heading from the homepage H1. Do not reset the repository or restore unrelated changes. Exact pre-change copies of these two files and their hashes are saved here.

Checks: CSS parsed; all 20 style rules scoped to :lang(ar); self-hosted Aref Ruqaa Arabic WOFF2 asset present; ESLint passed. Fluid size calculations checked at 375, 768, 1366 and 1920 CSS pixels. Browser visual checks could not run because the browser access host was unavailable. Product-name wrapping and diacritic appearance still require visual review.

No Admin, English-language styles, content, API, route, database, cart or inventory changes in this refinement.
