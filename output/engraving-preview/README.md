# Nameplate personalization — 2026-12-27

22 active set configurations; 19 include a nameplate. Reference image geometry now supports the current 19 standalone nameplate photos (some sets share a plate).

## Admin workflow

Open the purchase order and its personalized item, or the personalization quote request. PNG downloads contain the engraving on a transparent background. Enter the actual engraving area's width and height in millimetres, save, then download DXF. DXF contains closed letter outlines in millimetres; no font installation is required at the engraving workstation. Review the proof before manufacturing. The customer's product-photo preview is indicative; the flat production layout is fitted to the entered work area.

Without measured dimensions, PNG is a relative proof and DXF is unavailable. Product outer dimensions are not substituted for the engraving area. Logos/signatures still use the existing reviewed attachment workflow.

The example files here use illustrative 180 × 50 mm dimensions, not measured product dimensions. Do not manufacture these samples as product specifications.

## Validation

- 139 existing order/lead tests and 4 artwork tests passed.
- 3 additional admin export tests passed, covering private access, missing dimensions and quote exports.
- 114 frontend tests and production build passed; the additional reference-image regression test passed separately.
- All 21 supported font identifiers shaped Arabic, Latin and mixed text within the work area.
- Generated DXF reopened and passed its structural audit; only closed polylines, millimetre units.
- New nullable database fields migrated successfully.
- `catalog-verification.json`: live read-only set/plate/image checks.
- `personalization-flags-before.json`: previous flag values for the nine updated products.

Direct purchase still requires the existing product price/purchase settings and a configured personalization fee. The fee is currently unset; no price was invented. Until supplied, personalization uses the existing quote workflow.

No browser end-to-end visual verification was available in this session. Background proposals remain unapplied.
