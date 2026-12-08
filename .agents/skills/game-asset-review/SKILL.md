---
name: game-asset-review
description: Appraise a game asset against its reference, triangle budget, materials, rig, and named animations. Use after generation, bundling, or cleanup, before handing off an asset, and when diagnosing a visual or motion defect.
---

# Review a game asset

Review the exact file intended for delivery. Use the source image, brief, expected clips, triangle budget, and job manifest when available. Derive acceptance criteria from the request and record missing context that affects the verdict.

1. For a GLB, run `python3 scripts/inspect_glb.py /path/to/animated.glb` from this skill directory. Confirm the triangle and joint counts, materials, texture storage, and actual clip names and durations. Compare against agreed targets. This inspects the file's metadata. Verify that the asset imports and plays in the target application or an isolated Blender scene.
2. Inspect the rest pose from the front, side, and back. Turn off animation and align the front view to the torso. For a neutral-pose brief, check that the head and gaze face the same way as the torso and that the stance is balanced for the anatomy. Compare the silhouette, proportions, and distinctive details to the reference. Zoom in on thin or occluded areas for holes, fused parts, and incomplete textures. Check materials under neutral lighting. When evaluating a pale patch or apparent shadow, view the base color without lighting to see whether it is baked into the texture.
3. For an animated asset, inspect each expected clip independently. Play it and sample the start, key action poses, and end. Compare the first frame of the idle clip to the requested starting pose, especially if the target viewer starts with idle. Check that the motion reads as the named action, the rig deforms cleanly, and the feet and hands make contact where intended. Compare the ends of looped clips and check horizontal travel against the requested in-place or root-motion convention. Use side views or a ground plane where contact is ambiguous. A pose sheet can document the finding, and timing or foot sliding requires playback or frame-by-frame measurements.
4. Report whether the asset meets the brief, needs fixes, or has checks still open. Lead with the blocking issues. Name the affected clip, time or frame, view, or surface and describe the observed defect. Link to evidence from the reviewed export where useful. Report the scope of any viewer or engine checks. Give a clear repair direction when the evidence supports one.

Use Blender MCP if a connected review scene is available, or import into a fresh local Blender instance. Continue with structural checks if visual tools are unavailable and mark visual and motion checks pending. Keep the GLB and the user's open scene intact during the review. For a requested repair, use `blender-mcp-asset-cleanup` and review the new export. Use `combine-glb-animations` when compatible clips need assembling.
