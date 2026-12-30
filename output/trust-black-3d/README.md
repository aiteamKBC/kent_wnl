# Trust Black 3D import

The eleven supplied GLBs are copied byte-for-byte to this directory. The full-set
GLB combines those scenes using translation-only parent nodes, in metres/Y-up.
It preserves every source mesh and embedded image bufferView byte, material,
texture and material extension. The arrangement is new because the supplied
files contain individual pieces centered at the origin, not a complete set.

| Supplied file prefix | Existing product suffix |
|---|---|
| Desk_Pad | desk-pad |
| Desk_Nameplate | nameplate |
| Document_Tray_Black | document-tray |
| Pen_Holder_Black | pen-holder |
| Tissue_Box_Black | tissue-box |
| Phone_Stand_Black | phone-stand |
| Card_Holder | letter-holder |
| Memo_Holder | memo-holder |
| Calendar_Holder | note-holder |
| Coaster_Holder_Black | coaster-set |
| Covered_Box | stamp-box |

All product slugs start with `trust-black-`. Calendar_Holder is the 27 cm ringed
desk-note holder; Card_Holder is the 20 cm letter/card holder, matching the
catalog dimensions. The assembly is assigned to `trust-black-set`.

`manifest.json` records source hashes and assembly positions. `validation.json`
records the binary/graph/bounds checks. `assignments-before-*.json` records the
previous database links, and `published-*.json` records verified public links
after successful publication. Existing storage objects are never overwritten.

The import updates only `model_3d` and `updated_at`. It preserves the existing
`model_material` setting. These files have no material named `wood`, so the
viewer's exact-name recoloring does not alter their original materials.

The existing SetDetail/ProductMedia/ModelViewer3D path is reused, as with Linora:
the shared 3D button targets the full set or the selected component. No frontend
hardcoded asset substitution is needed for these small files.

Verification includes hash comparison of public downloads and the real Django
product detail view for all twelve products, including all component URLs.
The nine focused frontend tests for media selection, action gates and set colors
pass. Browser rendering was not visually verified because browser access is
unavailable in this session.
