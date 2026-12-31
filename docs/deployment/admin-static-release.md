# Admin static files: release check

Observed on 2026-12-31 at https://www.kent-wnl.com:
- /admin/login/: 200 HTML.
- /static/unfold/css/styles.css and /static/admin/kent/kent-admin.css: 200 CSS.
- /static/brand/kent-approved-on-dark-v1.svg: 403 HTML.
- /static/admin/kent/kent-header.css: 403 HTML.
- /static/admin/kent/kent-sidebar-tools.css: 403 HTML.

This confirms selective public static delivery failure. It does not establish whether the hosting cause is missing files, filesystem permissions, a deny rule, or the static directory mapping. Inspect the server access/error log for those exact paths. Do not treat a 403 HTML response as a valid image or stylesheet.

## Release procedure (run on the actual deployment host)

1. Publish backend/templates and backend/static from the SAME release. Do not upload only kent-admin.css or the frontend build.
2. With the production environment configured, run:

   python manage.py collectstatic --noinput --settings=config.settings.prod
   python manage.py verify_admin_assets --settings=config.settings.prod

3. Configure the web server /static/ mapping to that process's actual STATIC_ROOT. Confirm the web server user can traverse directories and read files. Correct only the applicable deny/mapping/permissions; do not use chmod 777 or expose private media.
4. Preserve the existing API/admin routing. On LiteSpeed, ensure /static/admin/kent/ and /static/brand/ are served as public static directories, not blocked as if they were authenticated /admin/ pages. Do not redirect missing assets to the SPA HTML.
5. After publishing the static tree, purge stale cached assets as needed, then run:

   python manage.py verify_admin_assets --settings=config.settings.prod --base-url https://www.kent-wnl.com

   This verifies exact public bytes for the critical logo and shell styles and exits unsuccessfully for 403, missing or stale responses. Do not declare the release successful until it passes.
6. In an authenticated desktop/mobile browser, verify the page heading, menu toggle, search, both language buttons, notification button, store link and beige logo. Check that every CSS/JS/font request is 200 with the right MIME type. No real orders are needed.

The Docker startup now checks all collected Kent admin assets before starting Gunicorn. A web-server 403 cannot be detected by this local check; the public --base-url check is mandatory after publication. This repository's scripts/deploy.sh and docker-compose.yml are placeholders, not a working Hostinger deployment pipeline. No production changes were made in this task.

## Implemented changes and evidence

- New versioned beige SVG embeds the exact home Wordmark JPEG with identical crop, colour matrix, alpha transfer and #dfc9a5 tint. No external embedded-image request. Unfold uses one logo for both admin theme modes.
- Sidebar remains dark in both themes; tools have explicit high-contrast foregrounds, active language states and focus indicators. Versioned shell CSS provides heading layout and mobile wrapping.
- Production settings collectstatic in an isolated output folder and 73-asset verification passed.
- Two SimpleTestCase tests passed: exact home logo source/filter, and rejection of missing/stale collected files.
- Isolated rendered Django sidebar tools preview at 390/1440 widths, both theme classes: logo loaded and controls have contrasting colors. This is not a full authenticated production browser test.

Rollback: restore the previous source/template/settings release and re-run collectstatic; retain that release's public static tree. The storefront and customer data are unchanged by these admin edits.

Overview follow-up: rendered the actual admin/index.html header and six-card markup with synthetic data and collected production CSS at 390, 1440 and 2456px. All six cards fit without horizontal page overflow; all requested preview static files loaded. Period selection submitted period=today. Public release checks now also cover overview.css, overview-layout.css, palette/type CSS and material icon font CSS. These layout checks do not validate live sales totals or replace the public post-deployment check.
