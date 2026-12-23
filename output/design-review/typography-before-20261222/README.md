# Typography refinement rollback

The saved integration files are exact copies from before this refinement, including all earlier fixes.

To revert only this design without losing subsequent work:
1. Remove the approved-type-refinement.css import from frontend/src/main.tsx.
2. Remove the kent-approved-type-refinement.css stylesheet link from backend/templates/admin/base_site.html.
3. Rebuild/reload the relevant application.

Do not reset Git or restore the entire repository. Both new CSS files may remain unused.
The manifest contains SHA-256 hashes of the original integration files.
