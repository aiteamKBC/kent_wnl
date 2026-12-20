# Consistent apparent set size

The user requested consistent proximity and apparent size within the frame, not
a change to camera angle, perspective, product geometry or colors.

All 19 reviewed set photographs now use the same 1000 × 700 transparent display
canvas. The visible product bounds (alpha ≥ 16) occupy 340,000 square units,
center horizontally at x=500, and rest on y=610. Scaling is uniform in both axes.
Every nontransparent edge and existing shadow is verified to remain in bounds.
This corrects unequal blank margins without cropping product pixels or making
wide sets appear much larger than taller arrangements.

`scripts/build_set_frames.py` reads the original cutouts and creates SVG wrappers
in `frontend/src/assets/set-frames/`. Each embeds the untouched product WebP and,
where available, its existing separate contact shadow. The wrappers have no
background and no color filters. They do not replace or overwrite source photos.
The manifest records source hashes and the geometry for reproducibility.

`normalizedSetImages.ts` feeds the shared `studioImageUrl` resolver, so existing
cards, gallery, catalogue, thumbnails and previews use consistent framing.
The special three-set home-only framing was removed to avoid double scaling.
Card layouts, Warm Champagne background and its 350ms hover remain unchanged.
Pieces, crystal and unrecognized future uploads keep their existing presentation.

Validation includes source-byte equality, equal visible area and baseline,
no-clipping checks, resolver coverage for all 19 sets, and the existing frontend
tests/build. The connected browser host is unavailable, so rendered responsive
layouts have not been visually verified in this session.

## Shop by piece category row

The same deterministic generator supports `--categories` for the six current
category photographs. Their 1000 × 750 transparent canvas uses a visible area of
250,000 square units, horizontal center x=500 and ground line y=640. This balances
the wide nameplate and taller phone stand without distorting their proportions.
The original images and contact-shadow bytes are embedded unchanged.

`categoryImageUrl` applies these wrappers only in the category row, for both its
default API-fed items and CMS-configured items. Unknown uploads retain their
existing presentation. Other appearances of the six products, card dimensions,
labels, navigation links and the Warm Champagne hover behavior are unchanged.
Geometry, non-clipping and embedded source-byte equality were checked for all six.
