# Nameplate templates

These templates were extracted from the user-supplied `الاشكال الجديده (1).dxf`.
The original sheet declares inches. The importer converts its coordinates to
millimetres (25.4 mm/inch), retains the original spline borders and ornaments,
and removes only the model labels in reviewed selection windows.

`manifest.json` records the extracted dimensions, customer lettering area,
original entity counts, and the numbered template choices. Rebuild using
`scripts/import_nameplate_dxf_templates.py <source.dxf>`. The importer also
creates a numbered contact sheet under `output/nameplate-dxf-reference/`.

Only `velora-nameplate` is automatically mapped from an unambiguous source
label. Other products require an explicit selection in the admin's
**قالب النيم تاج للحفر** field. Do not infer an association from a similar shape.
A set's explicit choice takes precedence over its component's choice.
New personalized requests record the resolved template to preserve the choice.

Full PNG and DXF exports use the same frame, decorative splines, customer text
outlines, and logo contours. Full exports use the template's original dimensions;
the separate legacy engraving-area dimensions do not resize the supplied frame.
CAD layers separate `NAMEPLATE_TEMPLATE`, `CUSTOMER_TEXT`, and `CUSTOMER_LOGO`.

PNG/JPG logos are traced from a bounded raster mask (transparent artwork uses
alpha; opaque artwork treats light background as unengraved). Review the result
before machining. Simple filled-path SVG logos are supported; unsupported SVG
effects or document attachments produce an actionable error instead of silently
omitting the logo. The personalized product photograph remains a separate PNG
proof and is not used to infer physical cutting geometry.

All exports retain the admin's existing access and confidentiality checks.
