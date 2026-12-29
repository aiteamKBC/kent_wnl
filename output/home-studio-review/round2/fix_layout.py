from pathlib import Path
p=Path('frontend/src/styles/home-studio.css');s=p.read_text('utf8').replace("#root [data-home-section=", "#root .kent-home [data-home-section=");p.write_text(s,encoding='utf8')
p=Path('output/home-studio-review/round2/verify.py');s=p.read_text('utf8');s=s.replace("page.wait_for_selector('.kh-set-media img')", "page.wait_for_selector('.kh-set-media img')\n  page.wait_for_selector('[data-home-section=categories] img')\n  page.wait_for_selector('[data-home-section=pieces] img')")
s=s.replace("[...document.querySelectorAll('[data-home-section=categories] img,[data-home-section=pieces] img,[data-home-section=sets] img')].every", "document.querySelectorAll('[data-home-section=categories] img,[data-home-section=pieces] img,[data-home-section=sets] img').length===12 && [...document.querySelectorAll('[data-home-section=categories] img,[data-home-section=pieces] img,[data-home-section=sets] img')].every")
p.write_text(s,encoding='utf8')
