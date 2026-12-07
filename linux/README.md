# PixelArtistry workflows for native ComfyUI on Linux

The UltraTex presets run VecShape, native Direct3D-V3, solid remeshing,
decimation and UltraTex. Use the 512 preset to start, the 1536 preset
for the full refinement cascade, or the 20,000-triangle preset for a
lighter mesh.

The [direct ComfyUI setup](#install-vecshape-and-ultratex-in-comfyui)
uses your ComfyUI Python environment and runs without Docker.

For a character from scratch, follow the [local character quickstart](../docs/game-asset-skills.md).
It covers models, the SkinToken and UniMate runtime, and the first OpenCode or terminal run.

## Docker prerequisites

This package was tested on Linux with an NVIDIA RTX 3090 (24 GB). Install
Docker with Compose and BuildKit, an NVIDIA host driver that supports CUDA
13.0, NVIDIA Container Toolkit, Python 3.11 or newer, and curl.
[Configure the NVIDIA runtime for Docker](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html#configuring-docker).
[Docker Compose GPU setup](https://docs.docker.com/compose/how-tos/gpu-support/).

Check the prerequisites before starting the model downloads:

```bash
nvidia-smi
docker info --format '{{.ServerVersion}}'
docker compose version
python3 --version
curl --version
```

## Install VecShape and UltraTex

From the repository root, run:

```bash
cd linux
python3 setup.py ultratex
export COMFY_UID="$(id -u)" COMFY_GID="$(id -g)"
preview_compose=(docker compose -f compose.yaml -f compose.ultratex.yaml)
"${preview_compose[@]}" build
```

Generate the INT8 VecShape DiT and FP16 decoder with the converter bundled
in the image. Use the same model directory whenever you start Compose.
Skip this command if you already have a complete `VecShape_int8` folder
from the same converter in that directory.

```bash
vecshape_model_dir="${COMFY_MODELS_DIR:-$PWD/models}"
"${preview_compose[@]}" run --rm --no-deps \
  --env CUDA_VISIBLE_DEVICES= \
  --volume "$vecshape_model_dir:/vecshape-models" \
  --entrypoint /opt/comfyui-venv/bin/python comfyui \
  /opt/ultratex-nodes/VecShape-ComfyUI-nodes/tools/quantize_vecshape.py \
  /vecshape-models/_VecShape_original /vecshape-models/VecShape_int8.part &&
mv -T "$vecshape_model_dir/VecShape_int8.part" "$vecshape_model_dir/VecShape_int8"
```

Start the server with `"${preview_compose[@]}" up -d`. Open
<http://127.0.0.1:8188/> and select **Workflows → PixelArtistry Linux →
UltraTex → 01_Default_Textured_512**. The first run uses the bundled example.
Use `"${preview_compose[@]}" down` to stop the server. Keep both Compose
files in your startup commands when using these presets.

| Setup profile | Workflows and weights |
| --- | --- |
| `retexture` | `00_UltraTex_Retexture`, about 13.3 GB of models. Start with the same Compose files and skip VecShape conversion. |
| `ultratex` | Retexturing, `01_Default_Textured_512` at a 300,000-triangle target, and `04_Low_Poly_Textured_512` at 20,000. About 39 GB of models plus 5 GB for the converted VecShape files. |
| `ultratex-high` | The 512 presets plus `01_Default_Textured_1536` at a 300,000-triangle target. About 49 GB of models plus the converted VecShape files. |

To add the cascade to an existing UltraTex installation, run
`python3 setup.py ultratex-high` and refresh the browser. The setup verifies
and reuses files already present. The pinned sources and checksums are in
[assets.json](assets.json). The FLUX.2 Klein base model is subject to its
[model license](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-9B).

For an image-to-mesh workflow, put your original color image in
**Source color image for geometry and texture**. Put the matching clay
render in **Matching clay render or source image**, or use the original
in both loaders. For the texture-only workflow, select an existing GLB
or OBJ and the matching color reference. The workflows export GLBs with a
2048 × 2048 embedded color texture to `data/output/3d/UltraTex/`.

The native Linux port uses the public FP32 Direct3D-V3 checkpoint files
with ComfyUI's native implementation. The Windows graph uses its own
INT8 refinement worker. The default and low-poly Linux presets use
solid remeshing after refinement.

The cascade profile also includes **01_VecShape_Direct3D_UltraTex_1536**.
This is the earlier Windows-style preset that follows the original
sampling and 500,000-triangle target and decimates immediately after
refinement. The optional TRELLIS.2 coarse-mesh switch requires the
weights from `python3 setup.py starter`. Use **01_Default_Textured_1536**
for the version with solid remeshing after refinement.

## Install the native TRELLIS.2 workflows

From the repository or extracted ZIP root, run:

```bash
cd linux
python3 setup.py starter
export COMFY_UID="$(id -u)" COMFY_GID="$(id -g)"
docker compose up --build -d
docker compose logs -f comfyui
```

Open <http://127.0.0.1:8188/> when ComfyUI is listening. In **Workflows →
PixelArtistry Linux**, open **01_Default_Textured_512** and click **Run**.
Both image loaders start with the same example image. Confirm that the
queue succeeds and a textured GLB appears in
`linux/data/output/3d/PixelArtistry/`.

Use Ctrl+C to exit the log viewer. Run `docker compose down` from
`linux/` to stop the service. Restart with `docker compose up -d` and keep
the same environment settings when starting it again. The bind-mounted
workflows, inputs, outputs, and weights persist across restarts.

### Startup settings

| Variable | Default | Use |
| --- | --- | --- |
| `COMFY_UID`, `COMFY_GID` | `1000`, `1000` | Export your numeric user and group IDs so ComfyUI can write the data directory. |
| `COMFY_GPU` | `0` | GPU index or UUID on the Docker host. List devices with `nvidia-smi -L`. |
| `COMFY_PORT` | `8188` | Port on the Docker host. The service listens on its loopback interface. |
| `COMFY_DATA_DIR` | `linux/data` | Absolute host path for workflows, input files, cache, and output. |
| `COMFY_MODELS_DIR` | `linux/models` | Absolute host path to the model library. The container mounts it read-only. |

Export both path overrides before running **both** setup and Compose.
For example, to reuse an existing ComfyUI model library while keeping
this package's input and output separate:

```bash
export COMFY_MODELS_DIR="$HOME/ComfyUI/models"
python3 setup.py starter
docker compose up -d
```

For a server on another machine, forward the port from your workstation
and open the same localhost URL. Substitute your SSH login and hostname.

```bash
ssh -N -L 8188:127.0.0.1:8188 user@linux-host
```

### Asset profiles

`setup.py` accepts multiple profiles. It resumes partial downloads, validates
SHA-256 before installing each asset, and adds only the workflows for the
selected profiles. Existing workflow JSONs are preserved.
The [manifest](assets.json) lists pinned download URLs and locations.

| Profile | Assets |
| --- | --- |
| `starter` | 15.6 GB of weights and the image for workflows 01 (512), 03, 04, and 05 |
| `high` | Starter plus 10.0 GB of 1024 and 1536 weights and the mesh sample for workflows 01 (1536), 02, and 06 |
| `clay` | 32.4 GB of BF16 weights for workflow 07, including the shared Qwen VAE |
| `character` | UltraTex 512, BF16 Qwen, SkinToken, UniMate v3, and FLAN-T5. Use the [character runtime](../docs/game-asset-skills.md#2-download-models-and-build-the-runtime) for rigging and animation. |
| `clay-int8` | INT8 ConvRot clay workflow using the same denoiser and Qwen3-VL encoder as image editing, plus the shared VAE and sample image |
| `edit` | 26.8 GB of weights for Qwen Image 2.1 Edit, including the shared Qwen VAE, plus its two example images |

Run `python3 setup.py high clay clay-int8 edit` from `linux/` to install all
built-in-node workflows. For just the cascade and the clay helper, use
`python3 setup.py high clay`. Run the same command after an interrupted
download to resume it. Refresh the browser after adding workflows.

Allow additional disk space for the container, caches, intermediate files,
and outputs. The weights and example inputs come from their original
publishers under their respective terms.

## Workflows

| File | Input and output |
| --- | --- |
| `01_Default_Textured_512.json` | Image to textured GLB at the 512 stage. Start here. |
| `01_Default_Textured_1536.json` | Image to textured GLB through the 512 → 1024 → 1536 cascade. |
| `02_Max_Detail_Geometry.json` | Raw TRELLIS.2 mesh to single-stage 1536 geometry. |
| `03_Multiview_512.json` | Front image plus optional left, back, and right views to a 512-stage mesh. Set each view's Load Image and mask nodes to **Always** before supplying that view. |
| `04_Low_Poly_Textured_512.json` | Textured mesh decimated to a target of 20,000 triangles. |
| `05_Low_VRAM_512_Geometry.json` | Single-stage 512 geometry export. |
| `06_Your_Mesh.json` | Existing mesh and aligned front normal map or clay render to 1536 geometry. |
| `07_Clay_Image.json` | Image to gray clay render. Preserve the subject's silhouette, pose, and camera view. |
| `07_Clay_Image_INT8.json` | Clay helper with the Windows workflow’s INT8 denoiser, encoder, prompt and sampler. |
| `Qwen Image 2.1 Edit.json` | Official image-edit workflow with an optional Prompt Enhancer. |

### Use your own image

1. Open **01_Default_Textured_512** for a first run or **01_Default_Textured_1536** for the three-stage version.
2. Upload your original image in **Source image for TRELLIS.2**.
3. Upload the same image in **Matching clay render or source image**, or supply a clay render aligned to the original.
4. Click **Run**. Open the saved GLB in a 3D viewer to inspect it. The textured variants bake materials into the GLB.

### Make a clay render

1. Install `clay` and open **07_Clay_Image**, or install `clay-int8` and open **07_Clay_Image_INT8**.
2. Upload your source image and run with the included prompt.
3. Review the PNG in `output/clay/`. Keep a clay render whose pose, silhouette, and camera view match your original.
4. Use this PNG as the Direct3D-V3 reference. Keep the original in the TRELLIS.2 input so the texture stage has the source colors.

### Refine a mesh or edit a source image

- **Existing mesh.** Install `high`, then open **06_Your_Mesh**. Select the coarse mesh in **Load 3D** and upload an aligned front normal map or grayscale clay render in **Load Image**. The supplied OBJ and normal map are a matched example pair.
- **Image editing.** Install `edit` and open **Qwen Image 2.1 Edit**. Use the first image as the subject and supply an optional second reference. Enter your edit instruction in the workflow. Enable **Prompt Enhancer** to rewrite the instruction using the separate Qwen 3.5 encoder. The official template starts with the enhancer off and saves PNGs to `output/`.

## Install VecShape and UltraTex in ComfyUI

Use a ComfyUI checkout that provides the native Direct3D-V3 and mesh
processing nodes. The tested revision is
[`59789a7f786c4dcee4926556472810861aee3c90`](https://github.com/Comfy-Org/ComfyUI/pull/18144).
If your current ComfyUI release lacks these nodes, use a separate checkout
of this revision with its own Python environment. Install ComfyUI's
requirements and a CUDA-enabled PyTorch build first. The tested combination
was Python 3.12 and PyTorch 2.13.0 with CUDA 13.0 on an NVIDIA RTX 3090. The host needs
an EGL implementation (`libEGL.so.1`), its OpenGL driver, `curl`, Git,
and a C compiler for Triton.

Run the following from this repository's `linux/` directory in Bash.
Set `comfy_root` and `comfy_python` to your ComfyUI source directory
and the Python executable it uses. Stop that ComfyUI instance before
installing nodes.

```bash
comfy_root="$HOME/ComfyUI"
comfy_python="$comfy_root/.venv/bin/python"
pixelartistry_linux="$PWD"
export COMFY_DATA_DIR="$comfy_root"
export COMFY_MODELS_DIR="$COMFY_DATA_DIR/models"

"$comfy_python" -c 'import torch; assert torch.cuda.is_available(); print(torch.__version__, torch.version.cuda)'
```

Install the pinned node packs using that environment. If you already use
any of these node packs at a different revision, use a separate ComfyUI
checkout for this setup.

```bash
(
  set -e
  mkdir -p "$COMFY_DATA_DIR/custom_nodes"

  install_node() {
    local repository="$1" revision="$2" destination="$COMFY_DATA_DIR/custom_nodes/$3"
    if [[ -e "$destination" ]]; then
      if [[ "$(git -C "$destination" rev-parse HEAD)" != "$revision" ]]; then
        printf 'Different node revision in %s\n' "$destination" >&2
        return 1
      fi
      return 0
    fi
    git init --quiet "$destination"
    git -C "$destination" fetch --quiet --depth=1 "$repository" "$revision"
    git -C "$destination" checkout --quiet --detach FETCH_HEAD
  }

  install_node https://github.com/Mstafa-awad/UltraTex-ComfyUI-nodes.git \
    4dea3ff0c61e0ec0aa82808ffe2299f14089db92 comfyui_ultratex_modular
  install_node https://github.com/city96/ComfyUI-GGUF.git \
    4dfc025e4be06ba9c210bd1189546f7af67f445d ComfyUI-GGUF
  install_node https://github.com/Mstafa-awad/VecShape-ComfyUI-nodes.git \
    3afe2c5b9dfb72bb77a5b35ee727d23457c8b9a8 VecShape-ComfyUI-nodes

  "$comfy_python" -m pip install gguf==0.17.1 moderngl==5.12.0 glcontext==3.0.0 \
    trimesh==4.9.0 threadpoolctl==3.6.0 scikit-image==0.25.2
  "$comfy_python" -c 'import gguf, moderngl, triton, trimesh, threadpoolctl, psutil, skimage'
  "$comfy_python" "$pixelartistry_linux/enable-egl.py" \
    "$COMFY_DATA_DIR/custom_nodes/comfyui_ultratex_modular/core/render.py"
)
```

Download the models and install the workflows into your ComfyUI workspace.
Choose `ultratex-high` to include the 1536 preset, or `retexture` if you
only want to bake textures onto a mesh you already have.

```bash
"$comfy_python" "$pixelartistry_linux/setup.py" ultratex
```

For the 512 and 1536 image-to-mesh presets, convert VecShape once. Skip
this step if the selected library already has the converted
`VecShape_int8` folder. The retexture profile also skips this step.

```bash
CUDA_VISIBLE_DEVICES="" "$comfy_python" \
  "$COMFY_DATA_DIR/custom_nodes/VecShape-ComfyUI-nodes/tools/quantize_vecshape.py" \
  "$COMFY_MODELS_DIR/_VecShape_original" "$COMFY_MODELS_DIR/VecShape_int8.part" &&
mv -T "$COMFY_MODELS_DIR/VecShape_int8.part" "$COMFY_MODELS_DIR/VecShape_int8"
```

Launch ComfyUI from the same Python environment. VecShape and the UltraTex
decoder use the base directory's `models/` path. If your weights live in
an external library, make that library available at `$COMFY_DATA_DIR/models`
with a directory symlink or mount before running setup.

```bash
cd "$comfy_root"
"$comfy_python" main.py --base-directory "$COMFY_DATA_DIR" --listen 127.0.0.1
```

In <http://127.0.0.1:8188/>, open **Workflows → PixelArtistry Linux →
UltraTex → 01_Default_Textured_512**, then click **Run**. Open the GLB
under `$COMFY_DATA_DIR/output/3d/UltraTex/` to check the bake. For a
retexture-only install, open **00_UltraTex_Retexture** and choose a mesh
and matching color reference first.

## Use the built-in-node workflows in an existing ComfyUI installation

The tested revision is
[`59789a7f786c4dcee4926556472810861aee3c90`](https://github.com/Comfy-Org/ComfyUI/pull/18144),
the native Direct3D-V3 preview. A compatible build needs the native
Direct3D-V3, TRELLIS.2, and mesh processing nodes. The Qwen profiles also
use the native Qwen Image 2.1 nodes.

From the package's `linux/` directory, point setup at the directories
used by your ComfyUI installation:

```bash
export COMFY_DATA_DIR="$HOME/ComfyUI"
export COMFY_MODELS_DIR="$COMFY_DATA_DIR/models"
python3 setup.py starter
```

If ComfyUI runs with a custom base directory or model library, use those
paths. Open the installed workflow from the sidebar, or drag an individual
JSON from [workflows/](workflows/) onto the canvas. With multiple frontends,
open the server that uses the compatible backend revision.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing node packs | For the **UltraTex** subfolder, start the server with both Compose files. For the built-in-node workflows, verify the pinned ComfyUI revision. The original Windows graphs require their own node packs. |
| Missing model | Run `setup.py` with that workflow's profile. Check that setup and Compose use the same model path, then refresh the page. Match the filename in the loader to the [manifest](assets.json). |
| SHA-256 mismatch | Verify the named path against the pinned source. Move the mismatched file aside before retrying. The setup checks existing checkpoints before using them. |
| Docker fails before starting | Check Docker access with `docker info` and inspect `docker compose config`. For GPU errors, check the host driver and Container Toolkit, then run `docker compose run --rm --entrypoint nvidia-smi comfyui` after the image has built. |
| Port is in use | Export another `COMFY_PORT`, start Compose again, and open the matching localhost port. |
| Permission denied writing output | Check the data directory's ownership and start Compose with your numeric `COMFY_UID` and `COMFY_GID`. |
| GPU runs out of memory | Free the selected GPU and try the 512 starter or **05_Low_VRAM_512_Geometry**. The 1536 preset and multiview inputs can need more memory, depending on the subject. |

## Validation and release checks

On a Linux RTX 3090, the pinned runtime ran the 512 and 1536 UltraTex
defaults on the bundled sample. Both output meshes had zero open
boundary edges after joining coincident positions across UV seams.
They had eight and eleven non-manifold edges, respectively. A
low-poly test mesh had 19,992 triangles and was watertight, with one
connected component. Retexturing an existing GLB also passed. The
workflow tests used the same pinned runtime layers in an existing
ComfyUI deployment. The Windows-style 500,000-triangle cascade and the
INT8 clay helper also ran on the bundled sample.

The packaged 512 starter completed on the pinned ComfyUI CUDA 13.0/PyTorch
runtime on an RTX 3090 and exported a GLB with embedded textures. Setup
verified all 20 pinned assets, installed the starter and full sets into
empty data directories, and reused checksum-verified model files.
The Compose configuration and source archive checksum were also checked.

A clean standalone Compose build and an end-to-end run of the direct
ComfyUI setup remain to be verified. From `linux/` on a GPU host with Docker access, run:

```bash
python3 setup.py starter
export COMFY_UID="$(id -u)" COMFY_GID="$(id -g)"
docker compose config -q
docker compose build --no-cache
docker compose run --rm --entrypoint nvidia-smi comfyui
docker compose up -d
curl --fail http://127.0.0.1:8188/system_stats
```

Then run the bundled **01_Default_Textured_512** example in the browser,
check that the GLB opens with its texture, and run `docker compose down`
when finished. To check the UltraTex profile, follow its setup above
with a clean build using `"${preview_compose[@]}" build --no-cache`,
run the bundled UltraTex example and inspect the resulting GLB.

To make a Linux-only shareable ZIP from a committed checkout, run this
from the repository root:

```bash
git archive --format=zip --prefix=PixelArtistry-Direct3D-V3-Linux/ \
  --output=PixelArtistry-Direct3D-V3-Linux.zip HEAD LICENSE linux
```

## Credits

The Linux workflows adapt the PixelArtistry graphs under the
[repository license](../LICENSE) and the [native ComfyUI preview example](https://github.com/Comfy-Org/ComfyUI/pull/18144).
The [Qwen edit template](https://github.com/Comfy-Org/workflow_templates/blob/332f91f2ffd7a22f69fe3fd253d3c9244e905d83/templates/image_qwen_image_2_1_image_edit.json)
is distributed under [Comfy Org's MIT license](licenses/Comfy-Org-MIT.txt).
