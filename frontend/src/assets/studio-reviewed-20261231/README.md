# Studio photo cleanup — 2026-12-31

Built-in `image_gen` was used in edit/background-extraction mode. Existing source files were retained. PNG masters and alpha-preserving WebP delivery copies are saved in this directory. The WebP copies are used by the site; conversion used quality 95 without resizing.

## Assets

- `lilac-clock.webp`: removes the opaque white background from `output/clean-product-photos/lilac-brown-clock-clean.png`. Bound only to the exact `clean-20261229/lilac-clock-eebcaf7e5057` photograph.
- `linora-nameplate.webp`: cleans the perimeter of `product-cutouts/linora-nameplate-studio-v1.webp`. Shared by product photos and the engraving renderer. The engraving outline was reviewed against the new canvas.
- `gold-pens.webp`: replaces reviewed photo `3d7c343239ddcd6696af254287eb94ef`, shared by the two catalogue records using that same photograph.
- `silver-pens.webp`: replaces reviewed photo `d19eaca31855063f29b6f7910ceace85`.
- `quadrad-opener.webp`: replaces reviewed photo `0db50d148ca54f03abf2a9ed847891fc`.

## Final prompts

Clock:

> Use case: background-extraction. Edit target: the supplied existing product photograph. Remove ONLY the white background and faint surrounding shadow, yielding true transparent alpha. Preserve the exact wooden envelope holder, its two panels, small circular gold clock, existing partial gold pen, black base, proportions, camera angle, wood grain, lighting and details. Do not redesign, invent missing portions, add text, alter clock markings or recolor. Clean natural antialiased perimeter with no white fringe or opaque rectangle. Keep original composition and canvas aspect ratio.

Linora:

> Use case: background-extraction. Edit the supplied exact product cutout. Refine ONLY the jagged outer perimeter and remove grey/white matte fringes around the wood and black base. Preserve the product photo pixel positioning, canvas size/aspect ratio, camera perspective, wood grain, gold metal plate and all existing text, lighting, dimensions and identity. No redesign, no moving or resizing the object. Output true transparent alpha outside the holder with smooth natural antialiased edges. Do not put any solid background or shadow rectangle. The product interior and plate must remain unchanged.

Gold pens, silver pens and Quadrad opener (one separate tool call for each source):

> Use case: background-extraction. Edit ONLY the supplied existing product photo: remove the residual white/grey paper halo around the object(s), scattered background flecks and the nearly transparent dark rectangular background veil. Produce genuinely transparent alpha everywhere outside the exact product silhouette. Preserve exactly the product count, shape, color, texture, reflections, perspective, original placement and canvas proportions. Do not redesign or add anything. Clean smooth natural antialiased edges without erasing fine metal details. No solid background, shadow rectangle, recoloring or new text.

## Verification and limits

- Browser inventory audit: 244 current set/piece primary images share the standard studio background in each theme. Evidence: `output/studio-background-audit/products.json` and contact sheets.
- The engraving preview also needed `background-blend-mode: normal`; the legacy multiply mode darkened the correct gradient.
- All six affected product records were re-rendered with the five reviewed assets. Evidence: `output/studio-background-audit/final/`.
- Linora name/title entry, gold/silver changes and mobile layout passed the browser check. Relevant frontend tests: 26 passed; TypeScript and Vite build passed.
- No database, price, order or crystal scene changes. This audit covers current primary catalogue photographs, not arbitrary future uploads.
- The metal plate has NOT been physically removed. The actual holder underneath it is not visible in the supplied photos. Gold/silver selection remains available; accurate bare-holder views need bare-holder photographs.
