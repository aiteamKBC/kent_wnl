"""Prepare original Trust Black GLBs and a lossless assembled scene; --apply publishes them.

Only model_3d on the twelve explicitly named products is assigned (plus updated_at).
Existing assignments are backed up; existing storage objects are never overwritten.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "output/trust-black-3d"
# Metres, Y up. Wrapper translations arrange the set without altering source meshes.
PARTS = [
    ("Desk_Pad", "desk-pad", (0, 0, .14)),
    ("Desk_Nameplate", "nameplate", (0, 0, -.17)),
    ("Document_Tray_Black", "document-tray", (-.50, 0, .17)),
    ("Pen_Holder_Black", "pen-holder", (.30, 0, -.22)),
    ("Tissue_Box_Black", "tissue-box", (.50, 0, .24)),
    ("Phone_Stand_Black", "phone-stand", (.62, 0, -.025)),
    ("Card_Holder", "letter-holder", (-.10, 0, -.37)),
    ("Memo_Holder", "memo-holder", (.44, 0, .02)),
    ("Calendar_Holder", "note-holder", (-.49, 0, -.18)),
    ("Coaster_Holder_Black", "coaster-set", (.16, 0, -.37)),
    ("Covered_Box", "stamp-box", (.44, 0, -.22)),
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_glb(data):
    magic, version, total, size, kind = struct.unpack_from("<5I", data)
    assert magic == 0x46546C67 and version == 2 and total == len(data)
    assert kind == 0x4E4F534A and len(data) <= 30 * 1024 * 1024
    doc = json.loads(data[20:20 + size])
    count, binary_kind = struct.unpack_from("<2I", data, 20 + size)
    assert binary_kind == 0x004E4942
    binary = data[28 + size:28 + size + count]
    assert len(binary) == count and 28 + size + count == len(data)
    assert len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0]
    assert not any(doc.get(k) for k in ("animations", "skins", "cameras"))
    assert set(doc.get("extensionsUsed", [])) <= {"KHR_materials_specular", "KHR_materials_clearcoat"}
    for image in doc.get("images", []):
        assert "bufferView" in image and "uri" not in image
    return doc, binary


def encode_glb(doc, binary):
    raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    binary += b"\0" * (-len(binary) % 4)
    return (struct.pack("<5I", 0x46546C67, 2, 28 + len(raw) + len(binary), len(raw), 0x4E4F534A)
            + raw + struct.pack("<2I", len(binary), 0x004E4942) + binary)


def merge(parts):
    keys = ("nodes", "meshes", "materials", "textures", "images", "samplers", "accessors", "bufferViews")
    out = {k: [] for k in keys}
    out.update(asset={"version": "2.0", "generator": "Kent lossless Trust Black assembly"},
               scene=0, scenes=[{"name": "Trust Black — eleven original pieces", "nodes": []}])
    binary = bytearray()
    extensions, required = set(), set()
    for slug, data, position in parts:
        doc, source_binary = read_glb(data)
        offsets = {k: len(out[k]) for k in keys}
        start = len(binary)
        binary.extend(source_binary)
        binary.extend(b"\0" * (-len(binary) % 4))
        extensions.update(doc.get("extensionsUsed", []))
        required.update(doc.get("extensionsRequired", []))
        d = copy.deepcopy(doc)
        for view in d["bufferViews"]:
            assert view.get("buffer", 0) == 0
            view["byteOffset"] = view.get("byteOffset", 0) + start
        for accessor in d["accessors"]:
            assert "sparse" not in accessor
            if "bufferView" in accessor:
                accessor["bufferView"] += offsets["bufferViews"]
        for image in d.get("images", []):
            image["bufferView"] += offsets["bufferViews"]
        for texture in d.get("textures", []):
            assert not texture.get("extensions")
            if "source" in texture:
                texture["source"] += offsets["images"]
            if "sampler" in texture:
                texture["sampler"] += offsets["samplers"]

        def texture_indices(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    if key.endswith("Texture") and isinstance(item, dict) and "index" in item:
                        item["index"] += offsets["textures"]
                    else:
                        texture_indices(item)
            elif isinstance(value, list):
                for item in value:
                    texture_indices(item)

        for material in d.get("materials", []):
            texture_indices(material)
        for mesh in d["meshes"]:
            for primitive in mesh["primitives"]:
                assert not primitive.get("extensions") and not primitive.get("targets")
                primitive["attributes"] = {k: v + offsets["accessors"] for k, v in primitive["attributes"].items()}
                if "indices" in primitive:
                    primitive["indices"] += offsets["accessors"]
                if "material" in primitive:
                    primitive["material"] += offsets["materials"]
        for node in d["nodes"]:
            assert not node.get("extensions") and "skin" not in node
            if "mesh" in node:
                node["mesh"] += offsets["meshes"]
            if "children" in node:
                node["children"] = [i + offsets["nodes"] for i in node["children"]]
        for key in keys:
            out[key].extend(d.get(key, []))
        out["scenes"][0]["nodes"].append(len(out["nodes"]))
        out["nodes"].append({"name": slug, "translation": position,
                             "children": [i + offsets["nodes"] for i in doc["scenes"][doc.get("scene", 0)]["nodes"]]})
        # Verify every embedded image/mesh byte survived the assembly unchanged.
        for i, view in enumerate(doc["bufferViews"]):
            target = out["bufferViews"][offsets["bufferViews"] + i]
            a, b, size = view.get("byteOffset", 0), target["byteOffset"], view["byteLength"]
            assert source_binary[a:a + size] == binary[b:b + size]
    out["buffers"] = [{"byteLength": len(binary)}]
    out["extensionsUsed"] = sorted(extensions)
    if required:
        out["extensionsRequired"] = sorted(required)
    return encode_glb(out, bytes(binary))


def prepare(source):
    DEST.mkdir(parents=True, exist_ok=True)
    parts, manifest = [], []
    for prefix, suffix, position in PARTS:
        matches = list(source.glob(prefix + "_*.glb"))
        assert len(matches) == 1, (prefix, len(matches))
        data = matches[0].read_bytes()
        read_glb(data)
        slug = "trust-black-" + suffix
        (DEST / (slug + ".glb")).write_bytes(data)
        parts.append((slug, data, position))
        manifest.append({"slug": slug, "source": str(matches[0]), "sha256": digest(data), "bytes": len(data)})
    combined = merge(parts)
    doc, _ = read_glb(combined)
    assert len(doc["scenes"][0]["nodes"]) == 11
    (DEST / "trust-black-set.glb").write_bytes(combined)
    manifest.append({"slug": "trust-black-set", "sha256": digest(combined), "bytes": len(combined),
                     "layout": {slug: position for slug, _, position in parts}})
    (DEST / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def publish(manifest):
    sys.path.insert(0, str(ROOT / "backend"))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    import django
    django.setup()
    import requests
    from django.core.files.base import ContentFile
    from django.db import transaction
    from apps.catalog.models import Product, validate_glb
    from apps.core.models import SiteSettings
    from apps.catalog.views import ProductDetailView
    from rest_framework.test import APIRequestFactory

    slugs = [m["slug"] for m in manifest]
    products = {p.slug: p for p in Product.objects.filter(slug__in=slugs)}
    assert set(products) == set(slugs), "Missing target products"
    assert all(p.collection.slug == "trust-black" for p in products.values())
    assert set(products["trust-black-set"].components.values_list("piece__slug", flat=True)) == set(slugs) - {"trust-black-set"}
    assert SiteSettings.get_solo().sets_show_model_3d, "Set 3D visibility is switched off"
    before = {s: {"model_3d": p.model_3d.name, "model_material": p.model_material} for s, p in products.items()}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    (DEST / f"assignments-before-{stamp}.json").write_text(json.dumps(before, indent=2), encoding="utf-8")
    uploaded = {}
    for entry in manifest:
        slug = entry["slug"]
        data = (DEST / (slug + ".glb")).read_bytes()
        assert digest(data) == entry["sha256"]
        filename = f'{slug}-{entry["sha256"][:12]}.glb'
        validate_glb(ContentFile(data, name=filename))
        storage = products[slug].model_3d.storage
        name = f"products/{slug}/3d/{filename}"
        if not storage.exists(name):
            name = storage.save(name, ContentFile(data, name=filename))
        url = storage.url(name)
        response = requests.get(url, timeout=(15, 60))
        assert response.status_code == 200 and digest(response.content) == entry["sha256"], slug
        uploaded[slug] = {"name": name, "url": url, "sha256": entry["sha256"]}
        print("Verified public model:", slug, flush=True)
    with transaction.atomic():
        locked = {p.slug: p for p in Product.objects.select_for_update().filter(slug__in=slugs)}
        for slug, p in locked.items():
            assert p.model_3d.name == before[slug]["model_3d"] and p.model_material == before[slug]["model_material"], "Concurrent edit; retry"
            p.model_3d = uploaded[slug]["name"]
            # Keep the existing material setting. These supplied GLBs have no "wood"
            # material, so the viewer retains their original black/leather/silver colors.
            p.save(update_fields=["model_3d", "updated_at"])
        # Exercise the real detail endpoint before committing the assignments.
        factory = APIRequestFactory()
        for slug in slugs:
            response = ProductDetailView.as_view()(factory.get(f"/api/products/{slug}/", {"lang": "ar"}), slug=slug)
            assert response.status_code == 200, slug
            assert response.data["model_3d"] == uploaded[slug]["url"], slug
            assert response.data["model_material"] == before[slug]["model_material"], slug
            if slug == "trust-black-set":
                assert len(response.data["components"]) == 11
                for component in response.data["components"]:
                    assert component["model_3d"] == uploaded[component["slug"]]["url"]
    (DEST / f"published-{stamp}.json").write_text(json.dumps(uploaded, indent=2), encoding="utf-8")
    print("Published and API-verified: 1 set + 11 pieces. Original materials preserved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    entries = prepare(args.source)
    print(f"Prepared {len(entries)} models; {sum(e['bytes'] for e in entries):,} bytes total", flush=True)
    if args.apply:
        publish(entries)
