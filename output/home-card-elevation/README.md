# Homepage card elevation

Implemented in `frontend/src/styles/home-card-elevation.css`, imported last in `frontend/src/main.tsx`. Existing unrelated working-tree edits were preserved.

- Light cards: warm ivory/cream surface, fine warm border, soft brown shadow.
- Dark cards: raised chocolate surface, bronze border, warm studio background.
- Full shells contain existing photos, titles, prices, availability, swatches and actions.
- Scope: homepage sets, categories, complementary pieces and crystal cards. Layout and content remain unchanged.
- No backend, product data, hero, video, image files or business logic changes. No new dependencies.

Browser checks: both themes at 1440, 768, 390 and 360px without horizontal overflow. Swatch selection and product-details navigation passed. Disabling/enabling the new stylesheet produced identical hero/video computed sizing and presentation, product text and link destinations. See `checks.json`.

Lint: no errors, two existing Fast Refresh warnings in ActionGate.tsx and Dropdown.tsx.

`npm run build` invokes the test suite first: 137 passed, 3 failed in engraving-fonts.test.mjs (font count, imported font weights, server/frontend font identifiers). Those tests read unchanged nameplate.ts, index.css and backend request_details.py; the card stylesheet/import is not involved. See `build.log`. Separate TypeScript/Vite compilation is recorded in `compile.log`.

Screenshots: light-full.png, dark-full.png and individual desktop/mobile sections in this folder. These show the actual application, not an injected proposal.
