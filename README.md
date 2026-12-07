# Direct3D-V3 + UltraTex for ComfyUI - sharp, textured 3D models from one image

For Linux, use the [native ComfyUI workflows and Docker quickstart](linux/README.md). The [game asset skills guide](docs/game-asset-skills.md) covers generation, animation bundling, review, and cleanup from OpenCode or Codex.

![One image > Direct3D-V3 refined geometry > UltraTex texture](docs/images/cover.jpg)

Turns **one image** into a **detailed, textured 3D model**, free and local in ComfyUI: TRELLIS.2 builds the coarse model, **Direct3D-V3** refines it at 1536, **UltraTex** paints it.

This pack is the installer and the workflows from my video. Everything here was measured on one PC: **RTX 5080 16 GB, 48 GB RAM, Windows 11, ComfyUI 0.45.4**. What was not tested is listed at the end; please read it.

**What Direct3D-V3 adds:** the same dwarf as TRELLIS.2 coarse mesh (left) and after the max-detail workflow (right).

![The same dwarf: TRELLIS.2 coarse mesh (left) and after the max-detail Direct3D-V3 workflow (right)](docs/images/dwarf_before_after.jpg)

## Which workflow?

All of them share one canvas: image > TRELLIS.2 > cleanup switch (WTiVo or remesh twice) > Direct3D-V3 > 3D previews > UltraTex texture stage. Workflows 01 to 05 can make the coarse mesh with **VecShape** instead of TRELLIS.2 (one switch in group 0, default VecShape, see below). Do not want a texture? Select groups 7 to 9 and bypass them.

| Workflow | What is different |
|---|---|
| **PixelArtistry_Direct3D_01_Default** | The standard pipeline. **Start here.** Coarse mesh from **VecShape** (default) or TRELLIS.2, switched with one boolean in group 0. Direct3D-V3 (cascade, 16 steps) reads the **grey clay image** you upload as a second image (make it with workflow 07, or upload your colour image there too). UltraTex texture. |
| **PixelArtistry_Direct3D_02_Max_Detail** | Most detail: you upload your colour image **and a grey clay version of it** (make it with workflow 07). Direct3D-V3 reads the clay image, TRELLIS.2 and UltraTex the colour image. Raw coarse mesh, single stage, 16 steps, `fdg` guidance at 9. |
| **PixelArtistry_Direct3D_03_Multiview** | Adds back, left and right images for Direct3D-V3. |
| **PixelArtistry_Direct3D_04_Low_Poly** | Decimates to 20,000 triangles before texturing: a game-ready character. |
| **PixelArtistry_Direct3D_05_Low_VRAM** | `max_tokens` at 75,000; the note lists the value per card size. |
| **PixelArtistry_Direct3D_06_Your_Mesh** | Refine a mesh that is already on disk. Direct3D-V3 only. |
| **PixelArtistry_Direct3D_07_Clay_Image** | Helper: turns your image into a grey clay render with Qwen Image 2.1 (about 4.5 minutes, 15 GB VRAM on my card). Upload the result in workflow 02. Needs the Qwen Image 2.1 models. |

> **State:** workflows 1 to 5 were assembled by script and load in ComfyUI without missing nodes or errors. **Workflow 05 has run end to end** (see "How much VRAM"), and **workflow 01 with VecShape** (29 November, 566 s on the dwarf). Workflows 02 to 04 share the canvas and texture stage but **have not been run yet** in this form.

### VecShape or TRELLIS.2 (workflows 01 to 05)

[VecShape](https://github.com/DreamTechAI/VecShape) (DreamTechAI, the Direct3D-V3 authors) makes the coarse mesh from your image. Workflow 01 uses **MostAadTech's VecShape nodes** ([Mstafa-awad/VecShape-ComfyUI-nodes](https://github.com/Mstafa-awad/VecShape-ComfyUI-nodes), all MIT) with an INT8 model. Measured on four characters (dwarf, paladin, minotaur, mech):

- **VecShape:** one watertight mesh in about 90 s, 4.8 GB VRAM peak (the same mesh under an 8 GB software limit). Direct3D-V3 runs faster on it and the result is far cleaner (for example 19,625 instead of 141,271 open edges on the mech).
- **TRELLIS.2:** keeps more fine surface detail: fur, hard-surface panel lines, faces.
- Both follow the outline of the image equally well.

With VecShape selected, the TRELLIS.2 part does not run at all. **The installer sets up VecShape too:** it installs MostAadTech's VecShape nodes, downloads the original model from [wushuang98/VecShape](https://huggingface.co/wushuang98/VecShape) once (17.4 GB, checked by SHA-256), converts it to the 4.7 GB INT8 folder `ComfyUI\models\VecShape_int8` with the nodes' own `tools/quantize_vecshape.py` and deletes the 17.4 GB afterwards. You need about 23 GB of free space while it does that. If you make the folder by hand, put the VAE of the original model into a folder named `vea` before you run the script, because the script expects that name and stops on `vae_decoder`. Without the model, set the switch in group 0 to `false` (TRELLIS.2).

The texture stage uses **MostAadTech's UltraTex Modular nodes** with GGUF models (FLUX.2 klein base 9B Q4_0, Qwen3-8B Q6_K): 10 views at 1024 with 25 steps, baked at 2048, albedo only. On bigger cards, raise `view_resolution` to 2048 and `texture_size` to 4096.

Workflows 1 to 5 need Direct3D-V3, UltraTex Modular, ComfyUI-GGUF, WTiVo and, for the VecShape switch, the VecShape nodes and model (all installed by this installer), plus **one node from [kijai/ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes)**, which this installer does not install because its requirements touch a package many other nodes share (OpenCV). Install it with ComfyUI Manager if ComfyUI reports it missing.

The image-to-3D part uses **ComfyUI's own TRELLIS.2 nodes** and their models.

## Results

![Dwarf: TRELLIS.2, Hi3D and Direct3D-V3 side by side](docs/images/three_way_dwarf.jpg)

Direct3D-V3 stays faithful to your image (faces, expressions, flat panels) and with default settings was 3 to 5 times faster than Hi3D on the same models (64 to 222 s against 5.5 to 16 minutes). Hi3D adds detail that is not in the image, repairs broken areas and gives a closed mesh. On a monster and a robot Hi3D was clearly ahead:

![Robot: TRELLIS.2, Hi3D and Direct3D-V3 side by side](docs/images/three_way_robot.jpg)

![Maximum detail: what the settings do](docs/images/max_detail_settings.jpg)

![Textured with UltraTex](docs/images/textured.jpg)

The textured models above were made with visualbruno's ComfyUI-UltraTex nodes, before the workflows moved to MostAadTech's UltraTex Modular nodes.

## Install (Windows)

1. Install [ComfyUI-Easy-Install](https://github.com/Tavris1/ComfyUI-Easy-Install) if you don't have it yet. Your ComfyUI must run **Python 3.12 with PyTorch 2.8 + CUDA 12.8**, with **Triton** installed (UltraTex needs it; the installer tells you if it is missing).
2. Install **64-bit Python 3.12** from [python.org](https://www.python.org/downloads/windows/) and keep "py launcher" ticked. Direct3D-V3 builds its own Python environment with it, so ComfyUI's packages stay untouched.
3. Request access to [DINOv3 ViT-H+](https://huggingface.co/facebook/dinov3-vith16plus-pretrain-lvd1689m) on Hugging Face (free, but needs an account). **Approval is manual and can take a while. Do this first.**
4. On this page: **Code > Download ZIP**. Unzip it into `ComfyUI-Easy-Install\Add-Ons\`.
5. Close ComfyUI and double-click `Install-Direct3D-V3-UltraTex.bat`.

Other portable installs: put the unzipped folder next to `python_embeded` and run the `.bat` there.

### What the installer does

- Checks the GPU, Python 3.12, your ComfyUI version and free disk space.
- Saves the package list of ComfyUI's Python before and after, and shows what was added.
- **Direct3D-V3 nodes** ([Mstafa-awad/Direct3D-V3_Comfyui_Nodes](https://github.com/Mstafa-awad/Direct3D-V3_Comfyui_Nodes), build of 26 November 2026): pinned commit, checked by SHA-256. Its own setup builds a private environment inside the node folder (about 7.6 GB) and downloads the INT8 weights (1.3 GB per stage) and DINOv3 (3.4 GB).
- **UltraTex Modular nodes** ([Mstafa-awad/UltraTex-ComfyUI-nodes](https://github.com/Mstafa-awad/UltraTex-ComfyUI-nodes)), **ComfyUI-GGUF** ([city96/ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF)) and **WTiVo nodes** ([Mstafa-awad/WTiVo-WatertightVoxel-ComfyuiNode](https://github.com/Mstafa-awad/WTiVo-WatertightVoxel-ComfyuiNode)): pinned commits.
- Adds `trimesh`, `moderngl`, `glcontext`, `scipy`, `einops`, `psutil`, `threadpoolctl` and `gguf` to ComfyUI's Python **only if they are missing**. It does a dry run first and stops if pip would change a package you already have. It never installs or changes Triton; it tells you if Triton is missing.
- **UltraTex models:** FLUX.2 klein base 9B Q4_0 GGUF (5.2 GB), Qwen3-8B Q6_K GGUF (6.3 GB), FLUX.2 VAE (0.3 GB), UltraTex LoRA (0.5 GB) and decoder (0.1 GB), checked by SHA-256 where a checksum is known. Files that are already in `ComfyUI\models` are kept.
- Copies the workflows into `ComfyUI\user\default\workflows\PixelArtistry\Direct3D-V3`, so they appear as the folder **PixelArtistry > Direct3D-V3** in ComfyUI's Workflows list. If you downloaded only the `.bat` (for example into `Add-Ons`), it downloads the workflows from this repository instead. It never overwrites a workflow that is already there.
- Safe to run twice. Prints how to undo everything at the end.

**Already have the models?** At the start the installer asks whether to download the missing models or skip all model downloads. Models already in the folders the installer uses (`ComfyUI\models`, and the Direct3D-V3 node folder for its own models) are never downloaded again either way. If your models are in another folder (set in `extra_model_paths.yaml`), choose skip: the installer does not look there. When you skip, it prints the folders and file names the nodes need.

Options: `Install-Direct3D-V3-UltraTex.bat NoModels` does the same as choosing "skip" (nodes and environments, no model download); `NoPause` runs without questions.

**WTiVo on RTX 20 / 30 / 40 cards:** the pack ships binaries for the RTX 50 series. On older cards, extract the "ForNonBlackwellgpu" archive inside its `build` folder, as its README describes.

## Linux

The [Linux Docker quickstart](linux/README.md#install-vecshape-and-ultratex)
includes VecShape, ComfyUI's native Direct3D-V3 refinement, solid remeshing
and headless UltraTex. Start with **01_Default_Textured_512** or choose
**04_Low_Poly_Textured_512** for a 20,000-triangle target. A texture-only
workflow can bake onto a mesh you already have. For an existing ComfyUI
checkout, follow the [direct setup without Docker](linux/README.md#install-vecshape-and-ultratex-in-comfyui).

The [native TRELLIS.2 setup](linux/README.md#install-the-native-trellis2-workflows)
uses ComfyUI's built-in nodes. The original Windows workflows in
`workflows/` require their own node packs. The standalone
`install_ultratex_linux.sh` script covers the texturing nodes and weights.

## How much VRAM

VRAM used by the Direct3D-V3 step alone. It follows the size of the model (the token count), not the resolution setting.

| Run | Tokens | VRAM reserved by Direct3D-V3 | RAM |
|---|---|---|---|
| Small character | 77,000 | 7.7 GB | 13.6 GB |
| Robot | 106,000 | 9.5 GB | 17.4 GB |
| Large model at the limit | 169,000 | 13.6 GB | 21.6 GB |
| 12 GB software limit, `max_tokens` 120,000 | 120,000 | 10.3 GB | 18.3 GB |
| 8 GB software limit, `max_tokens` 75,000 | 74,000 | 7.4 GB | 13.4 GB |
| 6 GB software limit, `max_tokens` 50,000 | 49,000 | 5.9 GB | 11.9 GB |

The limits were held by a second program on my 16 GB card. That is a software limit, **not a real smaller card**. Lowering `max_tokens` scales big models down, so they lose detail. With TRELLIS.2 in the same run, system RAM peaked at 42 to 45 GB of my 48 GB.

### The whole low-VRAM workflow under an 8 GB software limit

`PixelArtistry_Direct3D_05_Low_VRAM` as delivered, on a small character (60,832 tokens), with only about 8 GB of VRAM left free on my 16 GB card: **it ran through in 574 s, and no stage used more than 7.2 GB.**

| Stage | Time | Peak VRAM |
|---|---|---|
| Text encoder (Qwen3-8B GGUF) and cut-out | 92 s | 7.1 GB |
| TRELLIS.2 coarse mesh | 65 s | 7.2 GB |
| WTiVo cleanup | 34 s | about 1 GB |
| Direct3D-V3 cascade 512 > 1024 > 1536 | 190 s | 4.6 to 5.3 GB |
| UltraTex prepare, generate (25 steps) and bake | 194 s | 5.6 to 6.5 GB |

System RAM is the tight part: ComfyUI peaked at 20.6 GB of RAM. This is a software limit, not a real 8 GB card: ComfyUI saw a 16 GB card with 8 GB free, and on a real 8 GB card the desktop needs part of those 8 GB too. The UltraTex pack's author reports a real 8 GB RTX 5050 laptop card; that is his number, not mine.

## Settings that matter

| Setting | Value | Why |
|---|---|---|
| `max_tokens` + `token_fit` | 150,000, `shrink_to_fit` | The node's old default (50,000, preserve scale) refuses normal TRELLIS.2 meshes. This is also the VRAM dial. |
| `stage_mode` | `single_stage` for detail, `cascade` for a clean mesh | Cascade left 416 open edges instead of 34,282 on my test character, but simplified fine detail. |
| `steps` | 8, or 16 for maximum detail | 16 halved the loose pieces for almost double the time. 25 gave artefacts around the eyes. |
| `guidance_mode` | `fdg` with `fdg_high_scale` 9 for maximum detail | Slightly crisper at the same speed. |
| `accel_mode` | `lossless` | 2.8 times faster than `off`. `fast` was slower on my card. |

About the coarse mesh: a 512 mesh worked almost as well as a 1024 one, but the shapes must be there. Direct3D-V3 refines what the mesh has and does not rebuild what is missing. Cleaning the mesh first (remesh, WTiVo) gives a much cleaner result and needs less VRAM, and it costs some detail; on hard-surface models the raw mesh was sharper.

## What was tested, and what was not

Tested on the PC named above:

- All Direct3D-V3 numbers and images on this page, on ten models.
- The max-detail recipe as a workflow end to end from a fresh ComfyUI start (507 s for the whole job), in its earlier form without the texture stage.
- The installer on a clean folder with `NoModels`: see `docs/installer_test.md`.
- All seven workflow files load in ComfyUI without missing nodes or errors.
- `PixelArtistry_Direct3D_07_Clay_Image` end to end from a fresh ComfyUI start.
- `PixelArtistry_Direct3D_05_Low_VRAM` end to end from a fresh ComfyUI start under an 8 GB software limit, twice (4 and 25 texture steps).
- `PixelArtistry_Direct3D_01_Default` end to end with VecShape on the dwarf (566 s); the VRAM of that run was not recorded.
- VecShape INT8 versus TRELLIS.2 as the coarse mesh for the max-detail recipe, on four characters.

Not tested:

- **Workflows 02 to 04 and 06 as a run in their current form** (each with the new VecShape switch), workflow 05 with VecShape selected, and workflow 01 with TRELLIS.2 selected.
- **The model downloads of this installer** (my PC already had every model).
- Any other GPU; real 6, 8 or 12 GB cards; a PC with 32 GB RAM or less; Windows 10; a first-time Hugging Face login.
- WTiVo on a card older than the RTX 50 series.
- The Linux script.
- The max-detail recipe on more than one character.

## Licences

- **This repository** (installer, my workflows, images): MIT, see `LICENSE`.
- **Direct3D-V3** code and weights (DreamTechAI) and the INT8 weights and nodes (Mstafa-awad): MIT.
- **VecShape** weights (DreamTechAI) and MostAadTech's VecShape nodes: MIT. (The upstream VecShape code has two parts under the Tencent FlashVDM licence, which excludes the EU, UK and South Korea; MostAadTech's nodes replace them with their own code.)
- **DINOv3 ViT-H+** (Meta): DINOv3 License, gated. Not included; you download it with your own account.
- **UltraTex** (Yibo Zhang et al.): see the UltraTex project for its weights. **UltraTex Modular nodes** (Mstafa-awad): GPL-3.0.
- **ComfyUI-GGUF** (city96): Apache-2.0.
- **FLUX.2 klein base 9B** (Black Forest Labs; GGUF file by unsloth): **FLUX Non-Commercial License**. Not included. Read the licence yourself before you use the model or its results for paid work.
- **Qwen3-8B** (GGUF file by unsloth): Apache-2.0.
- **WTiVo** (Mstafa-awad): GPL-3.0-or-later.

No model weights are in this repository. Every file is downloaded from its original publisher.

## Undo

1. Close ComfyUI.
2. In `ComfyUI\custom_nodes`, delete `ComfyUI-Direct3D-V3` (this also removes its environment and models), `comfyui_ultratex_modular` and `WTiVo-WatertightVoxel-ComfyuiNode`. Delete `ComfyUI-GGUF` only if no other workflow of yours uses it.
3. The installer lists the packages it added to ComfyUI's Python; remove them with `python_embeded\python.exe -m pip uninstall NAME` if nothing else needs them.
4. Optional: delete the UltraTex models in `ComfyUI\models` and the workflows it added.

## Credits

Direct3D-V3 by [DreamTechAI](https://github.com/DreamTechAI/Direct3D-V3). VecShape by DreamTechAI. ComfyUI nodes for Direct3D-V3 and VecShape, acceleration, INT8 weights, multiview, UltraTex Modular and WTiVo by [MostAadTech](https://github.com/Mstafa-awad). UltraTex by Yibo Zhang et al. ComfyUI-GGUF by city96. TRELLIS.2 by Microsoft.
