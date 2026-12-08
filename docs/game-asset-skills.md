# Create a game character with local models

Start with a short description or a reference image. ComfyUI generates an
aligned clay image, builds a mesh with VecShape and Direct3D-V3, bakes a
2048 × 2048 base-color texture with UltraTex, rigs the character with
SkinToken, and generates motion with UniMate. The default output is one
`animated.glb` with a 20,000-triangle target and seven named clips:
`idle`, `walk`, `run`, `jump`, `attack`, `hit`, and `death`.

The model downloads and Docker build require a network connection. Image,
mesh, rig, and animation inference run in your ComfyUI instance. If you use
OpenCode to drive it, OpenCode uses the chat model you configure separately.
The Python runner also works from a terminal.

## 1. Get the project and check requirements

This recipe is for Linux on x86-64 with an NVIDIA GPU. The extended pipeline
was used on an RTX 3090 with 24 GB of VRAM. You need a driver compatible with
CUDA 13.0, Docker with Buildx and the NVIDIA Container Toolkit, Git, curl,
and Python 3.11 or newer. Allow about **80 GB for model assets and conversion**,
plus room for the Docker image, caches, and exports. For OpenCode usage,
[install OpenCode](https://opencode.ai/docs/) separately.
[Configure the NVIDIA runtime for Docker](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html#configuring-docker).

```bash
nvidia-smi
docker info --format '{{.ServerVersion}}'
docker buildx version
python3 --version

git clone --branch linux-vecshape-ultratex https://github.com/vesanieminen/PixelArtistry-Direct3D-V3.git
cd PixelArtistry-Direct3D-V3
```

If you only want a textured mesh, use the [standard Linux workflows](../linux/README.md#install-vecshape-and-ultratex)
in the ComfyUI browser. For OpenCode-driven rigging and animation, use the
extended runtime below or point the skill at an existing ComfyUI instance
with the same models and node interfaces.

## 2. Download models and build the runtime

Run these blocks from the repository root in the same Bash shell. The
`character` profile downloads and verifies these assets with the
[pinned model manifest](../linux/assets.json).

| Stage | Local models and node packs |
| --- | --- |
| Color image and clay reference | Qwen Image 2.1 BF16, Qwen3-VL text encoder, and the Qwen VAE |
| Shape and refinement | VecShape with DINOv2, native Direct3D-V3 512 with DINOv3, and BiRefNet foreground removal |
| Texture | UltraTex Modular and ComfyUI-GGUF, with FLUX.2 Klein, the text encoder, VAE, UltraTex LoRA, and decoder |
| Rig and animation | ComfyUI-SkinToken with SkinTokens weights and tokenizer, ComfyUI-UniMate with UniMate v3 and FLAN-T5, and headless Blender |

```bash
project_dir="$PWD"
export COMFY_DATA_DIR="$project_dir/linux/data"
export COMFY_MODELS_DIR="$project_dir/linux/models"
python3 linux/setup.py character
```

The extended build reuses the [pinned AI-box Dockerfile](https://github.com/vesanieminen/AI-box/blob/749a8ded1e20caad4376ac97734f2340c200975a/system/comfyui/ultratex/Dockerfile).
It includes the SkinToken input/output adapter and the UniMate rig
preparation used by the runner. The commands below run the container
directly from this project.

```bash
runtime_source="$COMFY_DATA_DIR/character-runtime"
blender_context="$COMFY_DATA_DIR/blender-build"
blender_archive="$blender_context/blender-5.3.0-linux-x64.tar.xz"
runtime_image="pixelartistry-character:local"

mkdir -p "$runtime_source" "$blender_context"
git -C "$runtime_source" init --quiet
git -C "$runtime_source" fetch --depth=1 https://github.com/vesanieminen/AI-box.git \
  749a8ded1e20caad4376ac97734f2340c200975a
git -C "$runtime_source" checkout --detach FETCH_HEAD

if [[ ! -f "$blender_archive" ]]; then
  curl -fL --retry 4 -C - \
    https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz \
    -o "$blender_archive.part" && mv "$blender_archive.part" "$blender_archive"
fi
printf '%s  %s\n' dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05 \
  "$blender_archive" | sha256sum --check &&
docker buildx build --load --target unimate \
  --build-context "skintoken_blender=$blender_context" \
  --tag "$runtime_image" "$runtime_source/system/comfyui/ultratex"
```

Convert the downloaded VecShape model once. Skip this block if the selected
model directory already contains a complete `VecShape_int8` made by the
same converter.

```bash
docker run --rm --user "$(id -u):$(id -g)" --env CUDA_VISIBLE_DEVICES= \
  --mount "type=bind,src=$COMFY_MODELS_DIR,dst=/vecshape-models" \
  --entrypoint /opt/comfyui-venv/bin/python "$runtime_image" \
  /opt/ultratex-nodes/VecShape-ComfyUI-nodes/tools/quantize_vecshape.py \
  /vecshape-models/_VecShape_original /vecshape-models/VecShape_int8.part &&
mv -T "$COMFY_MODELS_DIR/VecShape_int8.part" "$COMFY_MODELS_DIR/VecShape_int8"
```

## 3. Start ComfyUI

```bash
character_port=8188
mkdir -p "$COMFY_DATA_DIR/models"
docker run -d --rm --name pixelartistry-character \
  --gpus device=0 --user "$(id -u):$(id -g)" \
  --env NVIDIA_DRIVER_CAPABILITIES=compute,utility,graphics \
  --publish "127.0.0.1:$character_port:8188" \
  --mount "type=bind,src=$COMFY_DATA_DIR,dst=/data" \
  --mount "type=bind,src=$COMFY_MODELS_DIR,dst=/data/models,readonly" \
  "$runtime_image" --base-directory /data --listen 0.0.0.0 --port 8188 \
  --cuda-device 0 --reserve-vram 1.0 --offline \
  --extra-model-paths-config /opt/ultratex-extra-model-paths.yaml \
  --disable-all-custom-nodes --whitelist-custom-nodes \
  comfyui_ultratex_modular ComfyUI-GGUF VecShape-ComfyUI-nodes \
  ComfyUI-SkinToken local_ai_skintoken_io ComfyUI-UniMate

docker logs --tail 40 pixelartistry-character
curl --fail "http://127.0.0.1:$character_port/api/system_stats"
```

Wait for the API check to succeed. Open <http://127.0.0.1:8188/> to view
the queue or run the included Linux workflows. If port 8188 is in use, set
`character_port` to a free port before starting the container and give the
skill or runner that URL. Stop the container with
`docker stop pixelartistry-character`. Models, caches, and ComfyUI outputs
persist in the mounted directories.

## 4. Generate and review your first character

OpenCode discovers the skills in `.agents/skills/` when run from the
checkout. Start it with `opencode` and paste this into chat. [OpenCode skill discovery and loading](https://opencode.ai/docs/skills/)

```text
@comfyui-game-asset Create a moss-covered stone troll with amber eyes.
```

Or run the same pipeline directly from the repository root. Install Pillow in
a local Python environment for the default browser export.

```bash
python3 -m venv linux/data/character-cli
linux/data/character-cli/bin/python -m pip install Pillow
linux/data/character-cli/bin/python .agents/skills/comfyui-game-asset/scripts/create_asset.py \
  --base-url "http://127.0.0.1:${character_port:-8188}" \
  --image-prompt 'A moss-covered stone troll with amber eyes' \
  --output ./character-troll
```

Start with a new output directory. You get the textured GLB, the rigged
GLB, the individual clips, a job manifest, and the combined `animated.glb`.
The default run also writes `animated-web.glb` with base-color textures capped
at 1024 × 1024. It encodes opaque textures as quality-90 JPEG and keeps PNG
for material transparency. Ship `animated-web.glb` for the smaller download.
Pass `--no-web-export` to skip the extra GLB and run the skill without Pillow.
Open the intended export in Blender or your engine and play all the clips. The
[UniMate model weights](https://huggingface.co/Linzhan/UniMate) are licensed
CC BY-NC 4.0. Check the original model terms for your intended use.

The runner adds full-body framing and requests a transparent background. The default reference pose is neutral, with the head and gaze facing in the same direction as the torso.
Use `--raw-image-prompt` to send the prompt verbatim, or use
`--image /path/to/reference.png` in place of `--image-prompt` to use your own
image. Add `--clay /path/to/clay.png` to use a matching clay reference, or
`--skip-clay` to use the color image for both inputs. Use `--triangles` to
change the mesh target. Repeat `--animation NAME=PROMPT` and add
`--combine` for a custom bundled clip set.

## Choose a skill

| Skill | When to use it |
| --- | --- |
| [`comfyui-game-asset`](../.agents/skills/comfyui-game-asset/SKILL.md) | Create a textured, rigged, animated character from a prompt or reference. |
| [`combine-glb-animations`](../.agents/skills/combine-glb-animations/SKILL.md) | Bundle existing clips made for the same rig or rebuild a bundle after replacing a clip. Runs locally with Python 3. |
| [`game-asset-review`](../.agents/skills/game-asset-review/SKILL.md) | Check the exact export against the reference, triangle budget, and desired motion. Use after generation, bundling, or cleanup. |
| [`blender-mcp-asset-cleanup`](../.agents/skills/blender-mcp-asset-cleanup/SKILL.md) | Fix a specific problem and export a separate asset. Requires an active [Blender MCP connection](../.agents/skills/blender-mcp-asset-cleanup/references/connection.md). |

```text
@game-asset-review Check ./character-troll/animated.glb against its reference, the 20,000-triangle target, and all seven clips.
@blender-mcp-asset-cleanup Fix the jump landing in ./character-troll/animated.glb and export a separate GLB.
@combine-glb-animations Bundle the compatible idle.glb and walk.glb clips.
```

The review skill checks GLB metadata with Python 3. Use Blender or the
target engine for visual and playback verification.

### Use the skills in another project

From this repository root, copy all four directories into OpenCode's global
skill directory.

```bash
skill_dir="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills"
mkdir -p "$skill_dir"
cp -a .agents/skills/. "$skill_dir/"
```

For Codex, copy the same directories to
`${CODEX_HOME:-$HOME/.codex}/skills`. Keep generation and bundling installed
alongside each other so the runner can compose the final GLB.

### Troubleshooting and verification

- If the runner reports missing nodes, confirm it is pointing at the
  extended server. The standard mesh and texture setup omits SkinToken and
  UniMate. Check the container logs before retrying.
- If a model is missing, rerun `python3 linux/setup.py character` with the
  same data and model paths. Existing downloads are checked and reused.
- If a motion looks wrong, run the review skill, then regenerate or refine
  that clip and review the new export. The preview pipeline bakes base
  color only. It does not generate normal, roughness, metallic, or AO maps.

The generation pipeline, including SkinToken and UniMate, ran on the
existing Linux RTX 3090 runtime. The first-install commands are derived
from that pinned runtime. A fresh build and end-to-end run of this
standalone recipe remain to be verified.
