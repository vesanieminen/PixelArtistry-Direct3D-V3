#!/usr/bin/env python3
"""Combine independent skeletal animation clips on one matching GLB rig."""

import argparse
import copy
import json
import math
import struct
import sys
from pathlib import Path

JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942


class GLB:
    def __init__(self, path):
        self.path = path
        data = path.read_bytes()
        magic, version, byte_length = struct.unpack_from("<4sII", data)
        if (magic, version, byte_length) != (b"glTF", 2, len(data)):
            raise ValueError(f"{path.name} is not a GLB 2.0 file")
        json_size, json_type = struct.unpack_from("<II", data, 12)
        binary_size, binary_type = struct.unpack_from("<II", data, 20 + json_size)
        if json_type != JSON_CHUNK or binary_type != BIN_CHUNK or 28 + json_size + binary_size != len(data):
            raise ValueError(f"{path.name} must contain one JSON and one BIN chunk")
        self.doc = json.loads(data[20:20 + json_size])
        self.binary = memoryview(data)[28 + json_size:]
        buffers = self.doc.get("buffers", [])
        if len(buffers) != 1 or "uri" in buffers[0] or buffers[0]["byteLength"] > binary_size:
            raise ValueError(f"{path.name} must use an embedded buffer")
        if not self.doc.get("skins"):
            raise ValueError(f"{path.name} has no skinned rig")
        self.nodes = self.doc["nodes"]
        self.parents = {}
        for index, node in enumerate(self.nodes):
            for child in node.get("children", []):
                if child in self.parents:
                    raise ValueError(f"{path.name} has a node with multiple parents")
                self.parents[child] = index
        self.paths = [self.path_of(index) for index in range(len(self.nodes))]
        self.indices = {path: index for index, path in enumerate(self.paths)}
        if len(self.paths) != len(self.indices):
            raise ValueError(f"{path.name} has ambiguous node paths")

    def path_of(self, index):
        parts, seen = [], set()
        while index is not None:
            if index in seen:
                raise ValueError(f"{self.path.name} has a cyclic node graph")
            seen.add(index)
            parts.append(self.nodes[index].get("name") or f"#{index}")
            index = self.parents.get(index)
        return tuple(reversed(parts))

    def view_bytes(self, index):
        view = self.doc["bufferViews"][index]
        if view.get("buffer", 0) != 0 or view.get("extensions"):
            raise ValueError(f"{self.path.name} has an unsupported animation or bind buffer view")
        start = view.get("byteOffset", 0)
        end = start + view["byteLength"]
        if not 0 <= start <= end <= len(self.binary):
            raise ValueError(f"{self.path.name} has an out-of-range buffer view")
        return self.binary[start:end]

    def skin_bind(self, skin):
        joints = skin["joints"]
        if "inverseBindMatrices" not in skin:
            return {self.paths[joint]: () for joint in joints}
        accessor = self.doc["accessors"][skin["inverseBindMatrices"]]
        if (accessor["componentType"], accessor["type"], accessor["count"]) != (5126, "MAT4", len(joints)) or "sparse" in accessor:
            raise ValueError(f"{self.path.name} has an unsupported inverse-bind accessor")
        view_id = accessor["bufferView"]
        data = self.view_bytes(view_id)
        stride = self.doc["bufferViews"][view_id].get("byteStride", 64)
        offset = accessor.get("byteOffset", 0)
        return {self.paths[joint]: struct.unpack_from("<16f", data, offset + index * stride)
                for index, joint in enumerate(joints)}


def same_values(left, right):
    return len(left) == len(right) and all(math.isclose(a, b, rel_tol=1e-5, abs_tol=1e-6) for a, b in zip(left, right))


def rest_transform(node):
    if "matrix" in node:
        return (node["matrix"],)
    return (node.get("translation", [0, 0, 0]), node.get("rotation", [0, 0, 0, 1]), node.get("scale", [1, 1, 1]))


def check_compatible(base, source):
    def skins(glb):
        binds = [glb.skin_bind(skin) for skin in glb.doc["skins"]]
        return {frozenset(bind): bind for bind in binds}

    base_skins, source_skins = skins(base), skins(source)
    if base_skins.keys() != source_skins.keys():
        raise ValueError(f"{source.path.name} has different joint names or hierarchy from {base.path.name}")
    relevant = {path for skin in source_skins for path in skin}
    for skin, actual in source_skins.items():
        for path, matrix in actual.items():
            if not same_values(base_skins[skin][path], matrix):
                raise ValueError(f"{source.path.name} has a different inverse bind at {path[-1]}; retarget it first")
    for clip in source.doc.get("animations", []):
        relevant.update(source.paths[ch["target"]["node"]] for ch in clip["channels"])
    for path in relevant:
        for depth in range(1, len(path) + 1):
            ancestor = path[:depth]
            if ancestor not in base.indices:
                raise ValueError(f"{source.path.name} has no matching target on the base rig: {'/'.join(ancestor)}")
            a = rest_transform(base.nodes[base.indices[ancestor]])
            b = rest_transform(source.nodes[source.indices[ancestor]])
            if len(a) != len(b) or any(not same_values(x, y) for x, y in zip(a, b)):
                raise ValueError(f"{source.path.name} has a different rest transform at {ancestor[-1]}; retarget it first")


def combine(base, sources, destination):
    document = copy.deepcopy(base.doc)
    document["animations"] = []
    body = bytearray(base.binary)
    accessors = document.setdefault("accessors", [])
    views = document.setdefault("bufferViews", [])
    used_names = set()
    for source in sources:
        check_compatible(base, source)
        view_ids, accessor_ids = {}, {}

        def import_view(index):
            if index not in view_ids:
                view = copy.deepcopy(source.doc["bufferViews"][index])
                body.extend(b"\0" * (-len(body) % 4))
                view.update(buffer=0, byteOffset=len(body))
                body.extend(source.view_bytes(index))
                view_ids[index] = len(views)
                views.append(view)
            return view_ids[index]

        def import_accessor(index):
            if index not in accessor_ids:
                accessor = copy.deepcopy(source.doc["accessors"][index])
                if accessor.get("extensions"):
                    raise ValueError(f"{source.path.name} has an accessor extension that needs conversion")
                if source is base:
                    return index
                if "bufferView" in accessor:
                    accessor["bufferView"] = import_view(accessor["bufferView"])
                for key in ("indices", "values"):
                    if "sparse" in accessor:
                        sparse = accessor["sparse"][key]
                        sparse["bufferView"] = import_view(sparse["bufferView"])
                accessor_ids[index] = len(accessors)
                accessors.append(accessor)
            return accessor_ids[index]

        clips = source.doc.get("animations", [])
        for index, clip in enumerate(clips, start=1):
            clip = copy.deepcopy(clip)
            if clip.get("extensions"):
                raise ValueError(f"{source.path.name} has an unsupported animation extension")
            preferred = source.path.stem if len(clips) == 1 else clip.get("name") or f"{source.path.stem}_{index}"
            name, number = preferred, 2
            while name in used_names:
                name, number = f"{preferred}_{number}", number + 1
            used_names.add(name)
            clip["name"] = name
            for channel in clip["channels"]:
                target = channel["target"]
                if target.get("path") not in {"translation", "rotation", "scale"} or target.get("extensions"):
                    raise ValueError(f"{source.path.name} contains a non-skeletal or extended channel")
                target["node"] = base.indices[source.paths[target["node"]]]
            for sampler in clip["samplers"]:
                sampler["input"] = import_accessor(sampler["input"])
                sampler["output"] = import_accessor(sampler["output"])
            document["animations"].append(clip)

    if not document["animations"]:
        raise ValueError("No animation clips were found")
    write_glb(destination, document, body)
    return [clip["name"] for clip in document["animations"]]


def write_glb(destination, document, body):
    document["buffers"][0]["byteLength"] = len(body)
    body.extend(b"\0" * (-len(body) % 4))
    payload = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode()
    payload += b" " * (-len(payload) % 4)
    with destination.open("xb") as output:
        output.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(payload) + len(body), len(payload), JSON_CHUNK))
        output.write(payload)
        output.write(struct.pack("<II", len(body), BIN_CHUNK))
        output.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--base", type=Path, help="optional compatible base model; defaults to the first clip")
    parser.add_argument("clips", nargs="+", type=Path, help="GLBs containing the animations to bundle")
    args = parser.parse_args()
    base_path = (args.base or args.clips[0]).expanduser().resolve()
    clips = [path.expanduser().resolve() for path in args.clips]
    destination = args.output.expanduser().resolve()
    if destination.suffix.lower() != ".glb":
        parser.error("--output must end with .glb")
    base = GLB(base_path)
    sources = []
    for path in dict.fromkeys([base_path, *clips]):
        source = base if path == base_path else GLB(path)
        if source.doc.get("animations"):
            sources.append(source)
        elif path in clips:
            raise ValueError(f"{path.name} contains no animations")
    names = combine(base, sources, destination)
    print(f"{destination}: {len(names)} clips")
    for name in names:
        print(f"  {name}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, IndexError, struct.error) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
