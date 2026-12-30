from pathlib import Path
p=Path('scripts/prepare_home_studio.py');s=p.read_text('utf8');s=s.replace("candidate=((rgb.min(2)>175)","threshold=120 if key=='c61678f63b3de5f49e66c9c8e0022482' else 175\n candidate=((rgb.min(2)>threshold)");s=s.replace('lossless=True,method=6','quality=94,method=6');p.write_text(s,encoding='utf8')
