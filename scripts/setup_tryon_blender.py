"""Install the pinned official portable Blender build for local Windows previews."""
import hashlib
import shutil
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.tools' / 'blender'
ARCHIVE = ROOT / '.tools' / 'blender-4.5.9-windows-x64.zip'
URL = 'https://download.blender.org/release/Blender4.5/blender-4.5.9-windows-x64.zip'
SHA256 = '41da973b9bf95bb312cbeff4d1982feb13259b43c821686b9bafea4dfe5477cf'


def main():
    if (DEST / 'blender.exe').is_file():
        print(f'Blender already installed: {DEST / "blender.exe"}')
        return
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE.is_file():
        print('Downloading official Blender 4.5.9 LTS...', flush=True)
        with requests.get(URL, stream=True, timeout=(30, 120)) as response:
            response.raise_for_status()
            with ARCHIVE.with_suffix('.part').open('wb') as output:
                for chunk in response.iter_content(1024 * 1024):
                    output.write(chunk)
        ARCHIVE.with_suffix('.part').rename(ARCHIVE)
    with ARCHIVE.open('rb') as source:
        actual = hashlib.file_digest(source, 'sha256').hexdigest()
    if actual != SHA256:
        raise RuntimeError('Official Blender archive checksum does not match; installation stopped.')
    print('Verified archive. Extracting portable runtime...', flush=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        for item in archive.infolist():
            relative = Path(*Path(item.filename).parts[1:])
            target = (DEST / relative).resolve()
            if not target.is_relative_to(DEST.resolve()):
                raise RuntimeError('Invalid archive path')
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as source, target.open('wb') as output:
                    shutil.copyfileobj(source, output)
    print(f'Installed: {DEST / "blender.exe"}', flush=True)


if __name__ == '__main__':
    main()
