# Linora approved image replacement — 2026-12-23

Sources: `set-original.jpeg` and `desk-pad-original.jfif`, supplied by the user.
Final assets: `frontend/src/assets/product-cutouts/linora-set-20261223.webp` and `linora-desk-pad-20261223.webp`.

The images were processed directly with Pillow after explicit user approval. Connected white background pixels (including the enclosed gap below the set nameplate) became transparent; empty margins were cropped. Decoded RGB values are identical to the corresponding original crop, and WebP encoding is lossless. AI-generated previews were rejected and are not used by the project.

`python scripts/prepare_linora_images.py` reproduces the cutouts and records source hashes/crops in `processing.json`. `python scripts/build_set_frames.py` rebuilds the normalized set display frame using the established layout. Existing background CSS is unchanged.

The current storage keys are `products/linora-set/approved-20261223-r2.webp` and `products/linora-desk-pad/approved-20261223-r2.webp`. Versioned keys avoid stale cached images. The set image replaces its existing gallery primary, product card, collection cover and collection hero. The desk pad replaces its existing gallery primary and product card, and the set component serializer reads that updated primary. Other product fields and hidden gallery images remain unchanged.

The one-time database/storage updater is `scripts/update_linora_images.py`, run through Django shell from `backend`. It verifies upload bytes and all responsive renditions before switching six database image references in one transaction. Responsive images are serialized explicitly to avoid an empty-stream issue encountered with ImageKit and the cloud storage adapter. Original cloud objects are retained. Local rollback snapshots and old source images are in `backups/linora-20261223/` (intentionally ignored by Git).

Checks: production build including TypeScript; 12 image/presentation regression tests; 10 backend image visibility/public API tests; frontend lint (existing Dropdown fast-refresh warning). `scripts/verify_linora_images.py` checks live API references and downloads the 10 original/responsive image URLs, verifying transparency. Browser inspection is unavailable because the browser access host is disconnected.
