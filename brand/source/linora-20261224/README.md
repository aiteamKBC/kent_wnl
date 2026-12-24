# Final Linora full-set photo

Source supplied by the user: `set-final-original.jpeg` (retained unchanged).

Background extraction used the built-in imagegen tool. Selected output:
`frontend/src/assets/product-cutouts/linora-set-20261224-final.png`.
The website's existing shared studio background is retained. The display frame
embeds the selected PNG without re-encoding it. Low-alpha extraction specks are
excluded from occupied-area measurements so the set keeps the standard display scale.

Prompt: "Remove ONLY the plain cream background outside and between the objects,
replace it with genuine alpha transparency. Keep the complete desk set exactly
as supplied: the wooden side rails on the large plain black desk pad, every
accessory, pen, letter opener, coaster stack, gold nameplate, exact Arabic and
Kent lettering, wood grain, colors, proportions, perspective, arrangement, and
object edges. Do not redesign, redraw lettering, add stitches, change objects,
add or remove any item. Preserve original photograph pixels and appearance as
closely as possible. Keep all objects fully inside the frame with a small
transparent margin. No new background, no new props, no new text. Output a
transparent PNG suitable for layering onto the site's existing background."

The existing full-set image identity is mapped to this replacement in the shared
frontend resolver, covering card, collection, catalogue, detail, album and cart
views. Individual component photos, models, prices and database records are unchanged.
The previous files remain available for rollback. This is a local project change;
publishing the frontend is required to update the deployed website.
