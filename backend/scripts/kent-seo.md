# Kent WNL crawler files

Use only on the kent-wnl virtual host. The existing web server external app
named kent-wnl must point to the site's Gunicorn. This is a rule fragment,
not a replacement virtual host. See [OpenLiteSpeed proxy rules](https://docs.openlitespeed.org/config/reverseproxy/).

1. Back up the virtual host and environment outside the document root.
   In an isolated copy, insert kent-seo.rules above the **first** RewriteCond
   of the /index.html fallback, inside the current rewrite rules. Keep the
   existing API, admin, media, static and checkout routes intact.
2. Keep SEO_INDEXABLE=False on preview. Check the configuration using the
   installed server's syntax tester before reloading that isolated instance.
   Verify both routes reach Gunicorn with the original Host and HTTPS scheme.
   Expect a plain text global disallow on preview and an XML sitemap.
3. Before a separately approved production rollout, set SEO_INDEXABLE=True
   only for the public backend and reload kent-wnl-gunicorn.service.
   Check the upstream first with Host www.kent-wnl.com and X-Forwarded-Proto https.
   Stop if robots still has a global disallow, the sitemap advertises a wrong
   origin, or checkout loses noindex. Validate the vhost before applying rules.
4. Check public HTTPS GETs without following redirects. Require 200 text/plain
   at /robots.txt with Sitemap: https://www.kent-wnl.com/sitemap.xml and no
   blanket disallow. Parse /sitemap.xml as XML and verify the HTTPS host.
   Smoke test API, admin, checkout and assets. On failure restore the previous
   vhost first, validate and reload, then restore the previous environment
   and restart only the site's backend. Verify the restored routes.

The separate kent-storefront.rules fragment goes immediately after the
two-file rule, before the SPA conditions. Only enable after confirming
FRONTEND_DIST/index.html is readable by the application and testing the
direct upstream. It covers localized home and product detail pages with
ASCII slugs only. Keep other routes on their existing handlers, including
crystal and showroom, which the current Django resolver does not recognize.
Check a real product, missing product (404), tracking parameters and both
languages. Remove this fragment if HTML, query strings or assets regress.
Do not enable indexing on staging for these tests.

## Release checks

Run `python backend/scripts/check_public_seo.py --slug joooz-set` from the
repository root after release. Select an active product if the example is
retired. This read-only test expects public indexing, checks the original
HTML without JavaScript, and exits nonzero on failures. It is intentionally
separate from pre-release CI. A preview with indexing disabled should fail.

Before release record the deployed commit, retain the previous built frontend
and preserve the server's engraving edits separately. Do not deploy a build
with failed tests. If rollback is needed, restore the matching previous code
and frontend alongside the saved vhost and environment. Do not reset unrelated
server changes. These SEO changes require no database rollback.
