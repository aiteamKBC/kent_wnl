# Populated-cart language and layout correction — 24 December 2026

The reported English cart displayed Arabic product and finish names because those labels were saved when the item was added and rendered directly after a language switch. The earlier empty-cart route sweep did not exercise this persisted multilingual scenario. The five-column desktop card also left too little width for product names.

## Changes

- Added a shared display-only localization hook for cart, cart drawer and checkout. Labels are resolved using product/finish identifiers and the active language, including for existing saved carts.
- Crystal names use their Arabic/English fields. While translations are loading or unavailable, a label in the opposite language is not displayed; a localized generic label is used when necessary.
- Persisted identifiers, selected finish, price, quantity, image, purchase eligibility and customer personalization text are preserved. Checkout continues to submit the original cart data.
- Cart removal/addition notices cannot show a saved name in the opposite language.
- Product-list placeholder results are retained for filter changes in the same language, but not across language switches.
- Cart cards now give the name and finish a wider area beside the image, with quantity and monetary values below. Mobile keeps its two-column item header and full-width quantity controls.

## Verification

- **72 populated-cart cases:** carts originally saved in Arabic and English; switching in both directions, reloads, dark/light, widths 320/390/768/1100/1300/1440. No horizontal overflow; desktop name widths at least 200 px. Quantities/removal work, and language switching leaves saved cart contents unchanged.
- **8 populated drawer/checkout cases:** both languages and themes; correct labels and preserved saved data. No real orders or payments submitted.
- **60 page/language/theme cases:** home, sets, pieces, collections, crystal, catalogue, About, contact, corporate, orders, cart, checkout, personalization, product and crystal detail. No JavaScript errors. Two delayed-response switches also checked product-list language behavior.
- All **237 products, 19 collections, 26 finishes and 12 crystals** had names in the appropriate script in both API languages.
- The broad text extraction included `Website` from hidden anti-spam labels on Arabic contact/corporate/checkout forms. Source inspection confirms `aria-hidden`, offscreen placement and negative input tab index; browser checks of contact/corporate verified those properties. These are not visible mixed-language interface labels.
- **107 frontend tests passed**, including five new language/cache regression cases. Production build exit 0; lint exit 0 with the existing Dropdown Fast Refresh warning.

Customer-entered engraving text is intentionally not translated. The language-switch control intentionally names the other language. The audit is of interface/data labels, not text printed inside product photographs.

Evidence: `.qa/cart-language/`, including the English desktop and Arabic mobile screenshots, browser results, data scan, overlay cases, page-surface scan and final build/lint logs. Changes are local; no deployment or database edits were performed.
