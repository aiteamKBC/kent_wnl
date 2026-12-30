from pathlib import Path
s=Path('output/home-studio-review/interactions.py').read_text('utf8').replace("out=ROOT/'output/home-studio-review'","out=ROOT/'output/home-studio-review/round2'")
s=s.replace("page.wait_for_selector('.kh-set-media img')", "page.wait_for_selector('.kh-set-media img')\n page.wait_for_selector('[data-home-section=categories] img')\n page.wait_for_selector('[data-home-section=pieces] img')")
Path('output/home-studio-review/round2/interactions.py').write_text(s,encoding='utf8')
