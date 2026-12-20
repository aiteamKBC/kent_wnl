# Admin section ownership

Each product family has its own list and form: Crystal, Sets, and Pieces. Cross-family tabs were removed; related set components remain available inside their parent set, collapsed in the list until requested. Both set and piece management lists include drafts and standalone inventory; public API visibility rules are unchanged.

Prices & stock remains the shared bulk editor for sets and pieces and links back to their owning forms. Collections, finishes, and product types remain shared catalog settings. Home sections and home settings share their own tabs; Pages, Media slots, and Trust stats form a separate content group. Global settings, shipping, staff, requests, reviews, and system screens retain their existing responsibilities and permissions.

Crystal prices, visibility, stock, measurements, materials, and care are edited in Crystal. The customer details page now renders measurements, materials, care, availability, and SEO values from its API. Crystal checkout is not implemented; the admin now states that explicitly instead of offering an ineffective purchase switch. Existing stored values are retained. The approved bronze-scene presentation policy remains unchanged: reviewed covers use their studio scene, while original galleries remain stored.

The sidebar keeps all section links expanded. Search, language and notifications share a compact row, with store preview below. Spacing adapts to screen height and fits all 17 full-access links without scrolling at tested desktop heights of 768px and above. On shorter viewports, scrolling remains available so links are never clipped or hidden. No accordion or whole-sidebar scaling is used. Logout and permissions remain unchanged.

The settings form's announcement field now matches the existing `announcement_text` model/API field, fixing a form error without a database migration.

Validation uses an isolated SQLite database and temporary filesystem media, plus read-only local browser checks. Live catalog records are not edited during QA.
