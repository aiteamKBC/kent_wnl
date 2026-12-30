# Approved website logo — 24 December 2026

The public site's shared header and footer already use the supplied approved white/orange and black/orange PNGs. The admin still referenced the old gold artwork; its logo, compact icon and favicon now use versioned display assets containing the exact approved PNG bytes. The public favicon and PNG touch-icon reference were also updated.

`scripts/sync_approved_brand.py` publishes the display assets without changing or recoloring the source PNGs. The admin's existing sidebar color mapping is preserved: the appropriate artwork follows the sidebar background. Existing source assets and unrelated working-tree edits remain available.

Validation:

- 34 public/admin entry-point display cases passed; no recorded JavaScript errors.
- 12 Arabic/English, mobile/desktop and theme-switching logo checks passed.
- Embedded admin logo PNG bytes match the approved originals exactly.
- Frontend tests: 102 passed, 0 failed. Production build returned exit code 0.
- The verified local Django preview server was restarted to load its updated settings; it is running on port 8000. No deployment or database edits were performed.

Evidence: `.qa/global-logo/results.json`, `.qa/global-logo/build.log`, admin screenshots in `.qa/global-logo/`, and `.qa/check-approved-logo.py` output.

Scope: website interface branding and browser icons. Logo artwork printed inside product/catalogue photography and outbound email templates are separate content assets.
