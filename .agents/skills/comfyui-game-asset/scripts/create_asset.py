#!/usr/bin/env python3
"""Run the pinned Linux ComfyUI asset workflows from one command."""

import argparse
import json
import mimetypes
import re
import subprocess
import sys
import time
import uuid
from importlib.util import find_spec
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = SKILL_ROOT / "assets"
COMBINER = SKILL_ROOT.parent / "combine-glb-animations" / "scripts" / "combine.py"
WEB_EXPORTER = COMBINER.with_name("web_export.py")
DEFAULT_URL = "http://127.0.0.1:8188"

REFERENCE_FRAMING = (
    "Create a single full-body reference for 3D reconstruction. Preserve the character's design, "
    "colors, clothing, accessories, and visual style. Use a slightly elevated front three-quarter "
    "view with minimal perspective distortion. Center the character, show its entire silhouette "
    "with a clear margin, and keep limbs, hands, feet, and any tail or wings visible and separated "
    "where the anatomy allows. Unless the brief requests a specific pose, use a balanced, "
    "neutral rest pose suited to the character. Keep its hips, chest, neck, and head aligned "
    "on the same forward axis, with the gaze following that axis. Show the head and chest "
    "from the same three-quarter angle. For standing "
    "characters, plant the feet and relax the limbs with clear separation. Keep any tail "
    "in a relaxed position aligned with the body. Use soft neutral studio lighting and "
    "clearly readable surface detail. Output an RGBA PNG with a fully "
    "transparent background (alpha 0 outside the character). Omit scenery, pedestals, "
    "cast shadows, text, watermarks, and other characters."
)

DEFAULT_ANIMATIONS = (
    ("idle", "An object holds its neutral resting pose with its head facing forward and breathes gently in place."),
    ("walk", "An object walks in place."),
    ("run", "An object runs in place."),
    ("jump", "An object jumps up and lands in place."),
    ("attack", "An object lunges forward and pulls back."),
    ("hit", "An object briefly recoils in place."),
    ("death", "An object collapses to the ground."),
)


def log(message):
    print(message, flush=True)


class Comfy:
    def __init__(self, base_url, timeout):
        self.base = base_url.rstrip("/") + "/api/"
        self.timeout = timeout
        self.client_id = str(uuid.uuid4())

    def request(self, route, data=None, content_type=None, download=None):
        headers = {"Content-Type": content_type} if content_type else {}
        try:
            with urlopen(Request(self.base + route, data=data, headers=headers), timeout=90) as reply:
                if download is not None:
                    with download.open("xb") as target:
                        while block := reply.read(1024 * 1024):
                            target.write(block)
                    return None
                return json.load(reply)
        except HTTPError as exc:
            detail = exc.read(4000).decode(errors="replace").strip()
            raise RuntimeError(f"ComfyUI {route} returned HTTP {exc.code}: {detail}") from exc

    def json_post(self, route, document):
        return self.request(route, json.dumps(document).encode(), "application/json")

    def upload(self, path, subfolder, filename=None):
        filename = filename or path.name
        boundary = uuid.uuid4().hex
        mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        fields = {"type": "input", "subfolder": subfolder, "overwrite": "false"}
        body = bytearray()
        for key, value in fields.items():
            body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{filename}"\r\nContent-Type: {mime}\r\n\r\n'.encode())
        body.extend(path.read_bytes())
        body.extend(f"\r\n--{boundary}--\r\n".encode())
        reply = self.request("upload/image", bytes(body), f"multipart/form-data; boundary={boundary}")
        return str(PurePosixPath(reply["subfolder"], reply["name"]))

    def download(self, artifact, destination):
        route = "view?" + urlencode({key: artifact[key] for key in ("filename", "subfolder", "type")})
        temporary = destination.with_name(destination.name + ".part")
        self.request(route, download=temporary)
        temporary.rename(destination)

    def complete(self, label, graph, output_id, journal, directory, destination):
        reply = self.json_post("prompt", {"prompt": graph, "client_id": self.client_id})
        prompt_id = reply["prompt_id"]
        entry = {"stage": label, "prompt_id": prompt_id, "status": "queued"}
        journal["stages"].append(entry)
        write_manifest(directory, journal)
        log(f"{label} queued ({prompt_id})")
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            try:
                result = self.request(f"history/{prompt_id}").get(prompt_id)
            except (TimeoutError, URLError):
                time.sleep(3)
                continue
            if result is None:
                time.sleep(3)
                continue
            status = result["status"]["status_str"]
            entry["status"] = status
            write_manifest(directory, journal)
            if status != "success":
                for event, details in result["status"].get("messages", []):
                    if event == "execution_error":
                        raise RuntimeError(f"{label} failed in {details.get('node_type')}: {details.get('exception_message')}")
                raise RuntimeError(f"{label} ended with {status}")
            produced = result["outputs"].get(output_id, {})
            matches = [
                file for key in ("images", "3d") for file in produced.get(key, [])
                if file["filename"].lower().endswith(destination.suffix)
            ]
            if len(matches) != 1:
                raise RuntimeError(f"{label} returned {len(matches)} {destination.suffix} outputs from node {output_id}")
            self.download(matches[0], destination)
            entry.update(output=matches[0], local=str(destination.relative_to(directory)))
            write_manifest(directory, journal)
            log(f"{label} saved {destination}")
            return
        raise RuntimeError(f"{label} timed out waiting for {prompt_id}. Check the existing job in ComfyUI before retrying.")


def write_manifest(directory, journal):
    target = directory / "manifest.json"
    temporary = directory / ".manifest.json.tmp"
    temporary.write_text(json.dumps(journal, indent=2) + "\n")
    temporary.replace(target)


def graph(name, overrides):
    document = json.loads((TEMPLATES / f"{name}.json").read_text())
    for node_id, inputs in overrides.items():
        document[node_id]["inputs"].update(inputs)
    return document


def clip_argument(value):
    name, separator, prompt = value.partition("=")
    if not separator or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,59}", name) or not prompt.strip() or len(prompt.strip().splitlines()) != 1:
        raise argparse.ArgumentTypeError('use NAME=PROMPT, with a filename-safe name and one action per prompt')
    return name, prompt.strip()


def image_argument(value):
    path = Path(value).expanduser().resolve()
    if not path.is_file() or path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        raise argparse.ArgumentTypeError("select an existing PNG, JPEG, or WebP")
    return path


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", type=image_argument, help="existing color reference")
    source.add_argument("--image-prompt", help="generate the color reference with the Qwen BF16 graph")
    parser.add_argument("--raw-image-prompt", action="store_true",
                        help="send --image-prompt verbatim without adding 3D reference framing")
    clay = parser.add_mutually_exclusive_group()
    clay.add_argument("--clay", type=image_argument, help="existing aligned clay reference")
    clay.add_argument("--skip-clay", action="store_true", help="use the same color image in both mesh inputs")
    parser.add_argument("--animation", action="append", type=clip_argument, metavar="NAME=PROMPT",
                        help="repeat to replace the default grounded animation set")
    parser.add_argument("--combine", action="store_true",
                        help="bundle custom animations in one animated.glb; automatic for the default set")
    parser.add_argument("--no-web-export", dest="web_export", action="store_false",
                        help="skip the compact animated-web.glb when bundling")
    parser.add_argument("--output", type=Path,
                        help="new output directory; defaults to a unique character-* folder")
    parser.add_argument("--base-url", default=DEFAULT_URL, help="ComfyUI UI URL, before /api/")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--triangles", type=int, default=20000)
    parser.add_argument("--animation-cfg", type=float, default=3.0)
    parser.add_argument("--timeout", type=int, default=1800, help="seconds per queue job")
    args = parser.parse_args()
    if args.animation is None:
        args.animation = DEFAULT_ANIMATIONS
        args.combine = True
    if args.output is None:
        args.output = Path(f"character-{uuid.uuid4().hex[:8]}")
    names = [name.casefold() for name, _ in args.animation]
    if len(set(names)) != len(names):
        parser.error("animation names must be distinct")
    if not 0 <= args.seed <= 2**32 - len(names) or not 1 <= args.animation_cfg <= 10:
        parser.error("seed must fit all UniMate runs and animation CFG must be from 1 through 10")
    if args.triangles < 1 or args.timeout < 1 or urlsplit(args.base_url).scheme not in {"http", "https"}:
        parser.error("choose positive triangles and timeout, and an HTTP(S) ComfyUI URL")
    if args.image_prompt is not None and not args.image_prompt.strip():
        parser.error("image prompt cannot be empty")
    if args.raw_image_prompt and args.image_prompt is None:
        parser.error("--raw-image-prompt requires --image-prompt")
    return args


def run(args):
    if args.combine and not COMBINER.is_file():
        raise RuntimeError("--combine needs the combine-glb-animations skill installed alongside this skill")
    if args.combine and args.web_export:
        if not WEB_EXPORTER.is_file():
            raise RuntimeError("Update the adjacent combine-glb-animations skill to export animated-web.glb")
        if find_spec("PIL") is None:
            raise RuntimeError("Web export needs Pillow in this Python environment. Install Pillow or use --no-web-export.")
    directory = args.output.expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "animations").mkdir()
    subfolder = f"asset-jobs/{uuid.uuid4().hex[:12]}"
    artifact_root = f"3d/{subfolder}"
    journal = {"base_url": args.base_url, "server_job_folder": subfolder,
               "requested_animations": dict(args.animation), "stages": []}
    if args.image_prompt is not None:
        journal["image_prompt"] = (
            args.image_prompt if args.raw_image_prompt else f"{args.image_prompt.strip()}\n\n{REFERENCE_FRAMING}"
        )
    write_manifest(directory, journal)
    server = Comfy(args.base_url, args.timeout)
    needed = ["low-poly", "rig", "animate"]
    if args.image is None:
        needed.append("color")
    if args.clay is None and not args.skip_clay:
        needed.append("clay")
    classes = {node["class_type"] for stage in needed for node in graph(stage, {}).values()}
    missing = classes - server.request("object_info").keys()
    if missing:
        raise RuntimeError("The ComfyUI endpoint is missing nodes: " + ", ".join(sorted(missing)))

    def stage(label, workflow, overrides, output_id, destination):
        server.complete(label, graph(workflow, overrides), output_id, journal, directory, destination)

    color = args.image or directory / "color.png"
    if args.image is None:
        stage("Color reference", "color", {"67": {"text": journal["image_prompt"]}, "70": {"seed": args.seed},
              "9": {"filename_prefix": f"{subfolder}/color"}}, "9", color)
    color_input = server.upload(color, subfolder, "color" + color.suffix.lower())

    clay_input = color_input
    if not args.skip_clay:
        clay = args.clay or directory / "clay.png"
        if args.clay is None:
            stage("Clay reference", "clay", {"10": {"image": color_input}, "12": {"seed": args.seed},
                  "14": {"filename_prefix": f"{subfolder}/clay"}}, "14", clay)
        clay_input = server.upload(clay, subfolder, "clay" + clay.suffix.lower())

    textured = directory / "textured.glb"
    stage("Low-poly textured mesh", "low-poly", {
        "1": {"image": clay_input}, "622": {"image": color_input},
        **{node: {"seed": args.seed} for node in ("12", "431", "452")},
        "443": {"target_face_count": args.triangles},
        "454": {"filename_prefix": f"{artifact_root}/textured"},
    }, "454", textured)
    mesh_input = server.upload(textured, f"3d/{subfolder}", "textured.glb")
    rigged = directory / "rigged.glb"
    stage("SkinToken rig", "rig", {"1": {"model_file": mesh_input},
          "3": {"filename_prefix": f"{artifact_root}/rigged"}}, "4", rigged)
    rig_input = server.upload(rigged, f"3d/{subfolder}", "rigged.glb")
    clips = []
    for index, (name, prompt) in enumerate(args.animation):
        clip = directory / "animations" / f"{name}.glb"
        stage(f"UniMate {name}", "animate", {
            "4": {"mesh": rig_input},
            "6": {"prompt": prompt, "seed": args.seed + index, "cfg_scale": args.animation_cfg},
            "7": {"filename_prefix": f"{artifact_root}/animations/{name}"},
        }, "7", clip)
        clips.append(clip)
    if args.combine:
        bundled = directory / "animated.glb"
        log("Combining animation clips")
        result = subprocess.run([sys.executable, COMBINER, "--output", bundled, *clips], check=False)
        if result.returncode:
            raise RuntimeError(f"Could not bundle animations. The individual clips are in {directory / 'animations'}")
        journal["combined_glb"] = bundled.name
        write_manifest(directory, journal)
        if args.web_export:
            web = directory / "animated-web.glb"
            result = subprocess.run([sys.executable, "-B", WEB_EXPORTER, bundled, web], check=False)
            if result.returncode:
                raise RuntimeError(f"Web export failed. The original bundle is available at {bundled}.")
            journal["web_glb"] = web.name
            write_manifest(directory, journal)
    log(f"Done. Outputs and queue records are in {directory}")


if __name__ == "__main__":
    try:
        run(arguments())
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
