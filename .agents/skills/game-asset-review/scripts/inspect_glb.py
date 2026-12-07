#!/usr/bin/env python3
"""Summarize mesh, material, skin, and clip metadata from a GLB 2.0 file."""

import argparse
import json
import struct
from pathlib import Path


def load_document(path):
    with path.open("rb") as source:
        header = source.read(20)
        if len(header) != 20:
            raise ValueError("incomplete GLB header")
        magic, version, byte_length, json_length, chunk_type = struct.unpack("<4sIIII", header)
        if (magic, version, chunk_type) != (b"glTF", 2, 0x4E4F534A):
            raise ValueError("expected a GLB 2.0 with a JSON chunk")
        if byte_length != path.stat().st_size or json_length > byte_length - 20:
            raise ValueError("invalid GLB length")
        document = json.loads(source.read(json_length))
    if not isinstance(document, dict):
        raise ValueError("the GLB JSON chunk must contain an object")
    return document


def triangle_count(primitive, accessors):
    mode = primitive.get("mode", 4)
    if mode not in (4, 5, 6):
        return 0
    index = primitive.get("indices", primitive["attributes"]["POSITION"])
    count = accessors[index]["count"]
    return count // 3 if mode == 4 else max(0, count - 2)


def describe_clip(animation, accessors):
    times = [accessors[sampler["input"]] for sampler in animation["samplers"]]
    seconds = None
    if times and all(t.get("min") and t.get("max") for t in times):
        seconds = round(max(t["max"][0] for t in times) - min(t["min"][0] for t in times), 3)
    return {
        "name": animation.get("name"),
        "duration_seconds": seconds,
        "channels": len(animation["channels"]),
    }


def describe_image(image):
    if "bufferView" in image or image.get("uri", "").startswith("data:"):
        storage = "embedded"
    else:
        storage = "external" if "uri" in image else "unspecified"
    return {"name": image.get("name"), "storage": storage, "mime_type": image.get("mimeType")}


def summarize(document):
    accessors = document.get("accessors", [])
    meshes = document.get("meshes", [])
    triangles = [
        sum(triangle_count(primitive, accessors) for primitive in mesh["primitives"])
        for mesh in meshes
    ]
    nodes = document.get("nodes", [])
    return {
        "mesh_definitions": len(meshes),
        "triangles_by_mesh": triangles,
        "triangles": sum(triangles),
        "mesh_nodes": sum("mesh" in node for node in nodes),
        "skinned_mesh_nodes": sum("mesh" in node and "skin" in node for node in nodes),
        "joints_per_skin": [len(skin["joints"]) for skin in document.get("skins", [])],
        "materials": len(document.get("materials", [])),
        "textures": len(document.get("textures", [])),
        "images": [describe_image(image) for image in document.get("images", [])],
        "animations": [describe_clip(clip, accessors) for clip in document.get("animations", [])],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    args = parser.parse_args()
    try:
        report = summarize(load_document(args.asset))
    except (OSError, ValueError, IndexError, KeyError, TypeError) as error:
        parser.exit(1, f"{args.asset}: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
