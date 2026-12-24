# Functional audit — 24 December 2026

## Scope and environment

Tested the current local working tree, the frontend at `localhost:5173`, its local backend, and the connected catalogue through read requests. This is not confirmation that these changes are deployed. Existing uncommitted work was preserved. No production orders, payments, messages, admin saves or deletions were performed.

Browser coverage used Chromium with Arabic and English, desktop and mobile viewport emulation. It does not establish compatibility with every browser, physical device, or possible sequence of actions.

## Results

| Check | Result |
| --- | --- |
| Backend automated tests | 331 passed, isolated SQLite database and external storage disabled |
| Frontend automated tests | 102 passed after the checkout fix |
| Production frontend build / TypeScript | Passed |
| ESLint | No errors; one existing Fast Refresh warning in `Dropdown.tsx` |
| Migration consistency | No missing model migrations |
| Public route audit | 288 routes × 2 languages = 576 passing cases |
| Responsive route checks | Each case checked at 320, 390, 768 and 1440 pixels; no horizontal document overflow detected |
| Product and crystal details | All 237 products and 12 crystals, both languages: add/remove in cart and verify saved item identity |
| Purchase and personalization controls | Product availability checked against returned data; personalization restricted to applicable sets/nameplates |
| Internal links | 1,187 distinct collected links; all route paths belong to the route inventory |
| Set components | 217 component cards across all 19 sets: applicable cart actions and selected-piece preview/reset passed |
| Set albums | All 19 albums: opening, navigation, thumbnail selection and closing passed |
| Uploaded 3D models | All 11: actual loading, rotation, fullscreen toggle and return to photos passed |
| Personalization | Arabic/mobile and English/desktop: name/title entry, preview update, all 20 font options, engraving colors, available finishes, price toggle and mode tabs passed |
| Interactive catalogue | Both languages: piece preview/reset, previous/next navigation, 19-option set selector and available finish selection passed |
| Header and help controls | Mobile menu, focus/scroll behavior, Escape, navigation, theme, quote dialog, help and assistant entry points passed |
| Set listing filters | Responsive layout, dropdown visibility, sorting and search passed in both languages |
| Piece listing filters | All three dropdowns: selection updates URL/state, results finish loading, reset clears selection; sorting passed in Arabic/mobile and English/desktop |
| Forms and checkout | 12 passing browser scenarios: contact/inquiry, quote, corporate, assistant, COD and Paymob, each in both languages |
| Admin | 40 pages checked read-only, including available list/add/change forms; no page errors or document overflow detected |
| Patch whitespace | `git diff --check` passed |

The public route scan found no JavaScript page exceptions or broken images among the images inspected by the scan. Lazy images outside the loaded scan area are not exhaustively covered by that assertion. A temporary connection reset interrupted one case; a fresh rerun passed. Harness selector/import issues were corrected and affected checks rerun before accepting results.

Form and checkout browser tests blocked server writes and substituted validation failures followed by successful responses. This verifies client behavior, payloads, error handling and navigation; it does not prove that a real payment, external message or email was delivered. Backend integration behavior was exercised by the isolated automated suite.

## Fix made during this audit

Successful checkout clears the cart before the lazy result route necessarily finishes opening. The checkout guard could consequently redirect the customer back to the cart during this handoff. `CheckoutPage.tsx` now keeps the page mounted while the order mutation is pending or successful. Added a regression test covering empty-cart idle, pending and successful states. Repeated both checkout methods in Arabic/mobile and English/desktop successfully, then reran frontend tests and production build.

## Data and release limitations

- Only 3 of 237 catalogue products currently have prices; 2 are marked purchasable. Disabled purchase controls for the remaining selections are expected until the required data is supplied.
- The 12 crystals currently have neither prices nor uploaded 3D models. Cart selection works; purchasing and 3D cannot be certified as available for those records yet.
- The three legal routes still use `PlaceholderPage`; approved privacy, shipping/returns and terms content is outstanding.
- Public settings have no phone or WhatsApp value and `features.try_on` is false. Those features require configuration before their real external behavior can be tested.
- Real payment settlement/webhooks, external mail/WhatsApp delivery, microphone speech input, physical-device AR, and destructive/admin save workflows were not performed against production.
- No claim is made that every conceivable interaction or future data change is defect-free. The results above describe the tested cases and current data.

## Evidence

Detailed JSON results, scripts and logs are retained locally under `.qa/full-audit-20261224/` (ignored from source control): `browser-results.json`, `set-controls-results.json`, `models-results.json`, `forms-results.json`, `admin-results.json`, `extra-controls-results.json`, `piece-filters-results.json`, `controls-results.json`, `checks.json`, and the final frontend build/lint logs. The starting tracked diff was saved as `starting-changes.patch` before this audit.
