---
name: blender-mcp-asset-cleanup
description: Apply a user-directed mesh, material, rig, or animation cleanup to a game asset through Blender MCP. Use for targeted fixes such as tail motion, foot contact, mesh defects, or export cleanup with the existing rig and textures.
---

# Clean a game asset in Blender

Use the connected Blender MCP scene inspection and Blender Python tools. Call `get_scene_info` first to confirm the scene, armature, mesh, materials and actions. Use `look` or the available viewport capture tool for appearance or motion feedback. When Blender MCP is unavailable, see [connection guidance](references/connection.md) and report the missing connection.

1. Identify the asset and the specific cleanup requested. For a file input, work from a separate Blender copy of it. For an open scene, save a separate copy before edits that change mesh topology, rig or animation data. Save the finished GLB under a new name unless the user asks to replace the original.
2. Inspect the defect where it matters. For mesh defects, check the affected region, UVs and vertex weights. For motion cleanup, inspect the named action and problem frames and identify the bones involved. Compare planted-foot positions in world space for foot sliding. Ensure that loops meet at the seam in the requested root-motion convention.
3. Use `execute_blender_code` for the targeted edit. For animation fixes, preserve unrelated curves, actions, and the bind pose. For mesh edits on a skinned model, account for UV seams and weight transfer where topology changes. Use a matching rig or retarget transforms before copying incompatible actions.
4. Save the edited Blender copy when needed for iterative work, then export the requested GLB. Verify the corrected feature at representative frames or views, along with material and texture assignments, joint and clip counts, and any requested triangle budget. Return the output path and identify what was verified.

Use `game-asset-review` if the problem still needs diagnosing or the revised export needs a full review.
