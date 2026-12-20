# Warm Champagne: current product background

Uses the user's exact attached image, not a generated approximation or a CSS
gradient. The original is preserved at `docs/design/warm-champagne-original.png`;
the application uses `frontend/src/assets/product-warm-champagne-v1.webp`.

- Dimensions: 1536 × 1024; no resizing, cropping or color conversion.
- Lossless WebP: 1,200,308 bytes versus 2,093,625 bytes for the original PNG
  (42.7% smaller). Decoded RGB pixels were checked for exact equality.
- Original SHA-256:
  `c380d2249e4ad6bbc96378be0f2b9d66b3a3dd056426f9c1a31a09606d590599`.

The existing shared presentation stylesheet applies the asset only to reviewed
set/accessory stages and corresponding set/accessory backdrop attributes. The
background is centered and covers its existing container; foreground products
remain separate, contained and unchanged. Existing dimensions, responsive rules
and contact-shadow assets are retained. Crystal rules are unchanged. Following
the user's additional request, the home “Shop by piece” category tiles also use
the same background and hover treatment; their labels, sizes and links are intact.

Hover transitions the background color from white to #e6e6e6 in 350ms and uses
`background-blend-mode: multiply`. This blend operates exclusively on CSS
background layers; it does not darken products, shadows or controls. The former
accessory hover layer and animated shadow darkening are disabled. Touch devices
retain the static background; reduced-motion users receive no animation.

Unknown set/accessory photographs keep their original assets and receive
`data-background-review="required"` where their category is known. The read-only
catalogue/gallery audit is saved to `.qa/warm-champagne-image-audit.json` for review;
unmapped photographs are not automatically cut out or overwritten.

Audit result: 237 current products and their gallery responses checked, with no
unmapped photographs requiring review. All 236 inspected non-crystal presentation
assets contain transparency; none are fully opaque. Original product files were
not modified. These counts are a snapshot, not approval for future uploads.

Validation: production build, ESLint (one existing Dropdown Fast Refresh warning,
zero errors), 45 existing frontend tests, HTTP checks for both language routes,
the source asset, stylesheet and backend health. Browser visual inspection was
blocked by the unavailable connected browser host; desktop/tablet/mobile visuals
and the live hover animation were not visually verified.
