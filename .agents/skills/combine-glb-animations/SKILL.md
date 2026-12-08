---
name: combine-glb-animations
description: Combine separate skeletal animation GLBs from one compatible rig into a single GLB with one textured model and independently selectable named clips. Use for UniMate exports or Blender clips made on the same bind pose.
---

# Combine clips on one rig

Run [combine.py](scripts/combine.py) with the clips in the desired order. It retains the mesh, texture, skins and scene of the first file. Supply `--base static.glb` to use a separate compatible base. Single-clip inputs are named from their filenames. Multi-clip inputs keep their clip names, with numeric suffixes for duplicates.

From the directory containing this skill’s `SKILL.md`, run:

```bash
python3 scripts/combine.py \
  --output ./creature-asset/animated.glb \
  ./creature-asset/animations/idle.glb \
  ./creature-asset/animations/walk.glb
```

The script maps animation targets by node hierarchy and checks the joint names, rest transforms and inverse bind matrices. If the check fails, retarget the motion onto one common rig before combining. UniMate's canonical rig and the original SkinToken rig can differ even when the bone names match. For existing character clips with mismatched rigs, use the Blender MCP cleanup skill when the user asks for retargeting. The combiner supports embedded GLB skeletal translation, rotation and scale channels. Verify that the output imports as one model with all the expected action names. Use `game-asset-review` when the bundle needs visual and playback checks before handoff.

To make a browser copy of an existing animated GLB, run `python3 -B scripts/web_export.py animated.glb animated-web.glb` with Pillow installed. It keeps the rig and clips and reduces embedded base-color textures to at most 1024 × 1024.
