#!/usr/bin/env python3
"""Make a compact web copy of a textured, animated GLB from the asset skill."""

import argparse
import copy
from io import BytesIO
from pathlib import Path
import struct
import sys

from combine import GLB, write_glb


def texture_indices(value):
    """Find texture references in the core and extension material properties."""
    for name, child in value.items():
        if isinstance(child, dict):
            if name.endswith("Texture") and isinstance(child.get("index"), int):
                yield child["index"]
            else:
                yield from texture_indices(child)


def base_color_images(document):
    textures = document.get("textures", [])
    candidates, alpha, other = set(), set(), set()
    for material in document.get("materials", []):
        pbr = material.get("pbrMetallicRoughness", {})
        color = pbr.get("baseColorTexture")
        if color is not None:
            texture = textures[color["index"]]
            if "source" in texture and not texture.get("extensions"):
                index = texture["source"]
                candidates.add(index)
                if material.get("alphaMode", "OPAQUE") != "OPAQUE":
                    alpha.add(index)
        non_color = {name: value for name, value in material.items() if name != "pbrMetallicRoughness"}
        non_color["pbrMetallicRoughness"] = {name: value for name, value in pbr.items() if name != "baseColorTexture"}
        other.update(textures[index].get("source") for index in texture_indices(non_color))
    return candidates - other, alpha


def encode_image(data, keep_alpha):
    from PIL import Image

    kind = "PNG" if keep_alpha else "JPEG"
    with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as image:
        pixels = image.convert("RGBA" if keep_alpha else "RGB")
        pixels.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        encoded = BytesIO()
        if keep_alpha:
            pixels.save(encoded, format=kind, optimize=True)
        else:
            pixels.save(encoded, format=kind, quality=90, optimize=True)
    return encoded.getvalue(), "image/png" if keep_alpha else "image/jpeg"


def export_web(source, destination):
    glb = GLB(source)
    document = copy.deepcopy(glb.doc)
    views = document["bufferViews"]
    if any(view.get("extensions") for view in views):
        raise ValueError("web export expects buffer views without extensions")
    images = document.get("images", [])
    candidates, alpha = base_color_images(document)
    replacements = {}
    for index in sorted(candidates):
        entry = images[index]
        if "bufferView" not in entry or entry.get("mimeType") not in {"image/png", "image/jpeg"}:
            continue
        view = entry["bufferView"]
        aliases = {i for i, image in enumerate(images) if image.get("bufferView") == view}
        if not aliases <= candidates:
            continue
        if view not in replacements:
            replacements[view], mime = encode_image(glb.view_bytes(view), bool(aliases & alpha))
            for alias in aliases:
                images[alias]["mimeType"] = mime
    if not replacements:
        raise ValueError("no eligible embedded base-color texture to export")

    body = bytearray()
    for index, view in enumerate(views):
        data = replacements[index] if index in replacements else glb.view_bytes(index)
        body.extend(b"\0" * (-len(body) % 4))
        view.update(byteOffset=len(body), byteLength=len(data))
        body.extend(data)
    write_glb(destination, document, body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export_web(args.source, args.destination)
    print(f"Web GLB: {args.destination}")


if __name__ == "__main__":
    try:
        main()
    except (ImportError, OSError, ValueError, KeyError, IndexError, struct.error) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
