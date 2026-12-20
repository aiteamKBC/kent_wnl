# New from Kent banner background

The exact user-supplied gold-arch image is used only on `.kh-promo-card`.
The transparent product layer, content, actions and card geometry remain intact.
Other product backgrounds and the Crystal section are unchanged.

- Source preserved: `docs/design/promo-gold-arch-original.png` (2172 × 724).
- Runtime asset: `frontend/src/assets/promo-gold-arch-v1.webp`.
- Lossless conversion: decoded RGB pixels are identical; 1,240,904 bytes instead
  of 1,794,165 bytes (30.8% smaller).
- Source SHA-256: `36383dc19fa83733ca9edf27089802293b53b6336f641be36ab814176dbcb87a`.

Desktop uses a centered cover background with its dark left side behind the copy
and illuminated right side behind the product. In the existing mobile stacked
layout, the image is positioned behind the 240px photo region; the text below
retains a dark brown background for readability. No new image was generated.

The banner now selects the existing `kardian-dimentio-set` product, matching the
user's latest reference. Product photo, localized
name, subtitle and destination come from that same API record; earlier CMS
product-specific copy/image/link do not override this selected set. The corporate
and replay actions remain unchanged. No database product record is modified.
