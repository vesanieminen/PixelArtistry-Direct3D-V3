---
name: comfyui-game-asset
description: Create a new low-poly game character from a single prompt or reference image. Runs the PixelArtistry Linux ComfyUI mesh and texture workflows, SkinToken rigging, and a default UniMate animation set, then bundles the named clips into one GLB. Also supports custom clips.
---

# Create a game character from one prompt

Use the character prompt as the visual brief. Run [create_asset.py](scripts/create_asset.py) from a shell that can access the compatible ComfyUI server with the Linux mesh and texture nodes, SkinToken and UniMate installed. A grounded game character gets seven named actions by default: `idle`, `walk`, `run`, `jump`, `attack`, `hit`, and `death`. Walk and run are prompted in place for game-controlled movement.

Run with a Python environment that has Pillow installed. From the skill directory:

```bash
python3 scripts/create_asset.py --image-prompt 'A small moss-covered stone golem with amber eyes'
```

The runner uses Qwen Image 2.1 BF16, PixelArtistry `07_Clay_Image` and `04_Low_Poly_Textured_512`, SkinToken, and UniMate. The default run saves `animated.glb` with the full set and `animated-web.glb` for the browser in a new `character-*` directory. It also keeps the textured and rigged GLBs, each individual clip, and a manifest of ComfyUI jobs.

- The runner expands `--image-prompt` with full-body framing, a three-quarter view, visible limbs, simple lighting, and a request for an RGBA PNG with a fully transparent background. The default pose is neutral for the character’s anatomy, with the head and gaze aligned with the torso. The viewing angle comes from the camera. If a supplied reference already has a turned head, use an aligned reference for a neutral rest pose. Keep the user’s character design as the visual brief. Use `--raw-image-prompt` to reproduce an authored reference prompt exactly. The manifest records the prompt sent to Qwen.
- Accept an existing reference with `--image`, an aligned clay reference with `--clay`, or reuse the color image with `--skip-clay`. Set `--output` to choose a new output directory and `--base-url` to target a compatible ComfyUI server at another address. The default is `http://127.0.0.1:8188`.
- If the user specifies their own actions or a body plan that calls for a different set, pass a separate `--animation NAME=PROMPT` for each requested or appropriate action and pass `--combine`. Custom actions replace the grounded set. Keep each clip prompt to one action. `--animation-cfg`, `--seed`, and `--triangles` override defaults of CFG 3, seed 42, and 20,000 triangles.
- The web GLB caps embedded base-color textures at 1024 × 1024 and uses JPEG quality 90 for opaque materials. Textures that supply material transparency use PNG. Pass `--no-web-export` to skip this extra file. The runner then works without Pillow. If Pillow is missing and `uv` is available, run the same command with `uv run --with Pillow python` in place of `python3`.
- Bundling uses the adjacent combine-glb-animations skill. Use it separately when assembling clips from existing files.
- Use `game-asset-review` on the exported GLB before calling the asset game-ready. Use blender-mcp-asset-cleanup for a requested correction or when a concrete defect needs targeted cleanup within the task. UniMate v3 accepts up to 71 joints, and the released weights are CC BY-NC 4.0. Check the recorded job ID in ComfyUI before retrying a timed-out job.
