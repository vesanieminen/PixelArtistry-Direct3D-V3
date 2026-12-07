#!/usr/bin/env python3
"""Install the workflows and fetch the asset profiles selected by the user."""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
from shutil import copyfile
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SHARED_512 = {"direct3d-512", "background", "sample"}
ULTRATEX_512 = SHARED_512 | {"ultratex", "vecshape", "ultratex-512"}
CLAY_BF16 = {"clay", "qwen-vae", "sample"}
PROFILES = {
    "starter": SHARED_512 | {"starter"},
    "high": SHARED_512 | {"starter", "high", "direct3d-high"},
    "clay": CLAY_BF16,
    "clay-int8": {"clay-int8", "qwen-int8", "qwen-vae", "sample"},
    "edit": {"edit", "qwen-int8", "qwen-vae"},
    "retexture": {"ultratex", "background", "sample"},
    "ultratex": ULTRATEX_512,
    "ultratex-high": ULTRATEX_512 | {"direct3d-high", "ultratex-cascade"},
    "character": ULTRATEX_512 | CLAY_BF16 | {"character-animation"},
}

WORKFLOWS = {
    "starter": (
        "01_Default_Textured_512.json",
        "03_Multiview_512.json",
        "04_Low_Poly_Textured_512.json",
        "05_Low_VRAM_512_Geometry.json",
    ),
    "high": (
        "01_Default_Textured_1536.json",
        "02_Max_Detail_Geometry.json",
        "06_Your_Mesh.json",
    ),
    "clay": ("07_Clay_Image.json",),
    "clay-int8": ("07_Clay_Image_INT8.json",),
    "edit": ("Qwen Image 2.1 Edit.json",),
    "ultratex": ("UltraTex/00_UltraTex_Retexture.json",),
    "ultratex-512": (
        "UltraTex/01_Default_Textured_512.json",
        "UltraTex/04_Low_Poly_Textured_512.json",
    ),
    "ultratex-cascade": (
        "UltraTex/01_Default_Textured_1536.json",
        "UltraTex/01_VecShape_Direct3D_UltraTex_1536.json",
    ),
}


def matches(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest() == digest


def fetch(asset, destination):
    digest = asset["sha256"]
    if destination.exists():
        if not matches(destination, digest):
            raise ValueError(f"{destination}: existing file has a different SHA-256")
        print(f"Verified {destination.name}", flush=True)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")
    if not matches(partial, digest):
        print(f"Downloading {destination.name}", flush=True)
        subprocess.run(
            ["curl", "--fail", "--location", "--retry", "4", "--continue-at", "-",
             "--output", str(partial), asset["url"]],
            check=True,
        )
        if not matches(partial, digest):
            raise ValueError(f"{partial}: SHA-256 mismatch. Check or remove the partial file before retrying.")
    partial.replace(destination)
    print(f"Verified {destination.name}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profiles", nargs="*", metavar="PROFILE",
                        help=", ".join(PROFILES) + " (default: starter)")
    args = parser.parse_args()
    selected = args.profiles or ["starter"]
    unknown = set(selected) - PROFILES.keys()
    if unknown:
        parser.error(f"unknown profiles: {', '.join(sorted(unknown))}")

    data_dir = Path(os.environ.get("COMFY_DATA_DIR", ROOT / "data")).expanduser().resolve()
    model_dir = Path(os.environ.get("COMFY_MODELS_DIR", ROOT / "models")).expanduser().resolve()
    groups = set().union(*(PROFILES[name] for name in selected))
    assets = json.loads((ROOT / "assets.json").read_text())
    for asset in assets:
        if asset["profile"] in groups:
            relative = Path(asset["path"])
            destination = model_dir.joinpath(*relative.parts[1:]) if relative.parts[0] == "models" else data_dir / relative
            fetch(asset, destination)

    if "character-animation" in groups:
        # Transformers resolves the encoder's default revision from this local reference.
        encoder_root = data_dir / "cache/huggingface/hub/models--google--flan-t5-base"
        revisions = {
            Path(asset["path"]).parts[5]
            for asset in assets
            if asset["profile"] == "character-animation"
            and asset["path"].startswith("cache/huggingface/hub/models--google--flan-t5-base/snapshots/")
        }
        revision, = revisions
        refs = encoder_root / "refs"
        refs.mkdir(parents=True, exist_ok=True)
        reference = refs / "main"
        if reference.exists() and reference.read_text().strip() != revision:
            raise ValueError(f"{reference}: existing encoder cache points to a different revision")
        reference.write_text(revision)

    model_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "input").mkdir(parents=True, exist_ok=True)
    workflows = data_dir / "user/default/workflows/PixelArtistry Linux"
    workflows.mkdir(parents=True, exist_ok=True)
    for profile, filenames in WORKFLOWS.items():
        if profile in groups:
            for filename in filenames:
                target = workflows / filename
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    copyfile(ROOT / "workflows" / filename, target)
    print(f"Workflows: {workflows}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Setup failed: {error}")
