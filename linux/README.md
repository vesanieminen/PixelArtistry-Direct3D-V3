# PixelArtistry workflows for native ComfyUI on Linux

This port uses TRELLIS.2 to create a coarse mesh, native Direct3D-V3 to
refine it, and TRELLIS.2 with ComfyUI's native baker to texture it. The
workflow JSONs use ComfyUI's built-in nodes. The original PixelArtistry
workflows use a different node stack with UltraTex texturing.

## Quickstart

The tested platform is Linux with an NVIDIA RTX 3090 (24 GB). Install
Docker with Compose and BuildKit, the NVIDIA driver and NVIDIA Container
Toolkit, Python 3.11 or newer, and curl. The Dockerfile pins the
CUDA 13.0/PyTorch base image and ComfyUI preview from
[PR #18144](https://github.com/Comfy-Org/ComfyUI/pull/18144) at
`59789a7f786c4dcee4926556472810861aee3c90`.

From the repository root:

```bash
cd linux
python3 setup.py starter
COMFY_UID="$(id -u)" COMFY_GID="$(id -g)" docker compose up --build
```

Open <http://127.0.0.1:8188/>. In **Workflows → PixelArtistry Linux**, open
**01_Default_Textured_512** and click **Run**. Both image loaders come set to
the same example image. A run writes a textured GLB under
`linux/data/output/3d/PixelArtistry/`.

The service binds to localhost. Set `COMFY_PORT` to change the host port
or `COMFY_GPU` to select an NVIDIA GPU by index. For remote use, forward the
port with SSH. For a different data directory or an existing model library,
export absolute paths in `COMFY_DATA_DIR` and `COMFY_MODELS_DIR` before
running both setup and Compose. Models are mounted read-only in the container.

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
| `edit` | 26.8 GB of weights for Qwen Image 2.1 Edit, including the shared Qwen VAE, plus its two example images |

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
| `Qwen Image 2.1 Edit.json` | Official image-edit workflow with an optional Prompt Enhancer. |

To use a clay render, load the original image as the TRELLIS.2 input and
the clay image as the Direct3D-V3 reference. You can run the pipelines with
the same image in both loaders.

If you already run a compatible ComfyUI build, open the JSONs in
[workflows/](workflows/) directly and point the setup variables at your
ComfyUI data and model directories to install the sample inputs and weights.

## Validation

The packaged 512 starter workflow completed on the pinned ComfyUI runtime
on an RTX 3090 and exported a GLB with embedded textures. The setup script
and Compose configuration were checked separately. A clean Docker build
and launch is the remaining release check.

## Credits

The Linux workflows adapt the PixelArtistry graphs under the
[repository license](../LICENSE) and the [native ComfyUI preview example](https://github.com/Comfy-Org/ComfyUI/pull/18144).
The [Qwen edit template](https://github.com/Comfy-Org/workflow_templates/blob/332f91f2ffd7a22f69fe3fd253d3c9244e905d83/templates/image_qwen_image_2_1_image_edit.json)
is distributed under [Comfy Org's MIT license](licenses/Comfy-Org-MIT.txt).
