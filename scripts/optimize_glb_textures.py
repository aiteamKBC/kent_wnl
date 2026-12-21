"""Create browser GLBs with smaller photographic RGB textures; keep geometry unchanged.

Usage: python scripts/optimize_glb_textures.py <audit-directory>
The audit directory contains models.json and models/<slug>.glb downloaded from the public API.
Only named photo_atlas PNGs without alpha are recompressed, at original dimensions. A minimum
40 dB PSNR is required. Original source files are never changed. No external tools are needed.
"""
import io
import json
import math
import struct
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat


def read_glb(data):
    magic, version, size, json_size, json_kind = struct.unpack_from('<5I', data)
    assert magic == 0x46546C67 and version == 2 and size == len(data)
    assert json_kind == 0x4E4F534A
    document = json.loads(data[20:20 + json_size])
    binary_size, binary_kind = struct.unpack_from('<2I', data, 20 + json_size)
    assert binary_kind == 0x004E4942 and len(document['buffers']) == 1
    return document, data[28 + json_size:28 + json_size + binary_size]


def optimize(data):
    document, binary = read_glb(data)
    original_views = [dict(view) for view in document['bufferViews']]
    replacements = {}
    textures = []
    for image in document.get('images', []):
        if image.get('mimeType') != 'image/png' or image.get('name') != 'photo_atlas':
            continue
        view_id = image['bufferView']
        view = original_views[view_id]
        start = view.get('byteOffset', 0)
        photo = Image.open(io.BytesIO(binary[start:start + view['byteLength']]))
        photo.load()
        if photo.mode != 'RGB':
            continue  # Never discard transparency, masks, or other texture formats.
        for quality in [95, 98]:
            out = io.BytesIO()
            photo.save(out, 'JPEG', quality=quality, subsampling=0, optimize=True)
            encoded = out.getvalue()
            restored = Image.open(io.BytesIO(encoded))
            rms = ImageStat.Stat(ImageChops.difference(photo, restored)).rms
            mse = sum(value * value for value in rms) / len(rms)
            psnr = 10 * math.log10(255 * 255 / mse) if mse else 100
            if psnr >= 40:
                break
        if psnr < 40 or len(encoded) >= view['byteLength'] * 0.75:
            continue
        replacements[view_id] = encoded
        image['mimeType'] = 'image/jpeg'
        textures.append({'view': view_id, 'dimensions': list(photo.size), 'quality': quality,
                         'psnr_db': round(psnr, 2), 'before': view['byteLength'], 'after': len(encoded)})
    if not replacements:
        return data, []

    # Replace complete image bufferViews, preserving every geometry byte and its alignment.
    chunks = []
    cursor = 0
    shift = 0
    changes = []
    for view_id in sorted(replacements, key=lambda index: original_views[index].get('byteOffset', 0)):
        view = original_views[view_id]
        start, size = view.get('byteOffset', 0), view['byteLength']
        assert start >= cursor
        encoded = replacements[view_id]
        padded = encoded + b'\0' * ((size - len(encoded)) % 4)
        chunks.extend([binary[cursor:start], padded])
        changes.append((start, start + size, len(padded) - size, view_id))
        cursor = start + size
    chunks.append(binary[cursor:])
    new_binary = b''.join(chunks)
    for index, view in enumerate(document['bufferViews']):
        original = original_views[index]
        start = original.get('byteOffset', 0)
        shift = sum(delta for _, end, delta, _ in changes if end <= start)
        view['byteOffset'] = start + shift
        if index in replacements:
            view['byteLength'] = len(replacements[index])
        else:
            assert all(start + original['byteLength'] <= begin or start >= end for begin, end, _, _ in changes)
            assert new_binary[view['byteOffset']:view['byteOffset'] + view['byteLength']] == binary[start:start + original['byteLength']]
        assert view['byteOffset'] % 4 == original.get('byteOffset', 0) % 4
    document['buffers'][0]['byteLength'] = len(new_binary)
    encoded_json = json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode()
    encoded_json += b' ' * (-len(encoded_json) % 4)
    new_binary += b'\0' * (-len(new_binary) % 4)
    size = 28 + len(encoded_json) + len(new_binary)
    output = (struct.pack('<5I', 0x46546C67, 2, size, len(encoded_json), 0x4E4F534A)
              + encoded_json + struct.pack('<2I', len(new_binary), 0x004E4942) + new_binary)
    read_glb(output)
    return output, textures


def main():
    root = Path(__file__).resolve().parents[1]
    audit = Path(sys.argv[1])
    destination = root / 'frontend/src/assets/models'
    destination.mkdir(parents=True, exist_ok=True)
    imports, entries, report = [], [], []
    for model in json.loads((audit / 'models.json').read_text(encoding='utf-8')):
        slug = model['slug']
        assert slug.replace('-', '').isalnum()
        original = (audit / 'models' / f'{slug}.glb').read_bytes()
        packed, textures = optimize(original)
        if not textures:
            continue
        filename = f'{slug}-optimized.glb'
        (destination / filename).write_bytes(packed)
        symbol = f'model{len(imports)}'
        imports.append(f"import {symbol} from '@/assets/models/{filename}?url'")
        entries.append(f'  [{json.dumps(model["url"])}, {symbol}],')
        report.append({'slug': slug, 'original_bytes': len(original), 'optimized_bytes': len(packed),
                       'reduction_percent': round(100 * (1 - len(packed) / len(original)), 1),
                       'geometry_bytes_identical': True, 'textures': textures})
    manifest = ('// Generated by scripts/optimize_glb_textures.py. Exact source URLs keep future uploads independent.\n'
                + '\n'.join(imports) + '\n\nconst optimized = new Map<string, string>([\n'
                + '\n'.join(entries) + '\n])\n\n'
                + 'export const optimizedModelSource = (source: string) => optimized.get(source) ?? source\n')
    (root / 'frontend/src/lib/optimizedModels.ts').write_text(manifest, encoding='utf-8')
    (audit / 'texture-optimization.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps([{key: value for key, value in row.items() if key != 'textures'} for row in report]), flush=True)


if __name__ == '__main__':
    main()
