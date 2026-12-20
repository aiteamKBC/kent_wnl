# Approved product background

Superseded by [the approved pearl/greige background](product-pearl-greige-background.md).
This document records the earlier direction only.

The mocha/champagne environment is a background-only presentation change for
sets and accessories. It uses existing reviewed transparent product photographs;
it does not regenerate products or change API records, pricing, inventory or
checkout behavior. Crystal retains its separately approved presentation.

Asset: `frontend/src/assets/product-mocha-champagne-v1.png`.
Generated with the built-in image generation tool, using the approved two-piece
preview as a style reference. No CLI or external API runner was used.

The shared product stage covers home cards, set/piece listings, product galleries
and the catalogue. `backdropAttributes` extends the same environment to existing
image layouts in the promo, zoom, album, cart, checkout, orders, collection views,
care images and personalization preview, without adding layout wrappers.
Only recognized photographs use cutouts; unreviewed uploads pass through intact.
The background remains the same during hover and in both themes.

## Generation prompt

Create a reusable EMPTY product photography BACKGROUND PLATE derived faithfully
from the supplied approved reference. Remove ALL products, the tray, pen holder,
their shadows and reflections, the center divider and outer border. Output ONE
uninterrupted landscape 3:2 studio scene, no panels. Match the beautiful smoky
mocha champagne background of either reference panel: upper left broad diffuse
warm champagne softbox glow; elegant single sweeping gently curved architectural
backdrop seam ascending toward upper right; rich warm brown midtone backdrop,
darker upper right. Foreground lower 45 percent is satin polished dark warm
graphite-brown stone with very fine subtle texture and soft diffuse illumination,
slight reflective sheen but NO object reflections. Seam and glow restrained so
real cutout products can be placed in front. Center midtones sufficiently luminous
to make black products legible. Photorealistic refined luxury studio photography,
natural depth, extremely subtle grain, no orange cast. Empty floor and backdrop
ONLY, no props, no pedestals, no platforms, no gold streaks, no glitter, no objects,
no text, no logos, no framing. Keep same lighting, palette and materials as
approved reference. This exact background will sit behind unchanged real product
images in a website.

## Verification

Live catalogue audit: all 237 current primary product photographs have reviewed
image mappings (see `.qa/mocha-coverage.json`). The local server returns the new
asset and shared stylesheet successfully. Build, lint and existing frontend tests
are recorded under `.qa/mocha-*`. Browser visual inspection was unavailable
because the connected browser host could not be reached.
