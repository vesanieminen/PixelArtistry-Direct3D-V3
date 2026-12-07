# Game asset skills

Each skill's `SKILL.md` is the OpenCode entry point. Use the skill ID in a prompt to choose the step you need.

| Skill | When to use it | What you get |
| --- | --- | --- |
| [`comfyui-game-asset`](../.agents/skills/comfyui-game-asset/SKILL.md) | Create a character from a prompt or reference image. | A textured GLB, a SkinToken rig, and seven default actions or a custom set of UniMate clips. The default run bundles the clips into `animated.glb`. |
| [`combine-glb-animations`](../.agents/skills/combine-glb-animations/SKILL.md) | Bundle clips made for the same rig or rebuild a bundle after replacing a clip. | One GLB with independently selectable named animations. The tool checks the rigs' hierarchy, rest transforms, and inverse binds. |
| [`game-asset-review`](../.agents/skills/game-asset-review/SKILL.md) | Check a new export before using it, diagnose a problem you can see, or verify a revised asset. | A read-only appraisal of the exact export, with mesh and rig counts, visual observations, clip checks, and any remaining fixes. |
| [`blender-mcp-asset-cleanup`](../.agents/skills/blender-mcp-asset-cleanup/SKILL.md) | Fix a specific problem after you know what needs to change. | A separate edited asset and verification of the repair. |

Generate or assemble the asset, then review the exported GLB against the source reference and intended motion. If the review finds something like a baked texture patch, floating feet, or a jump that never lands, use the finding to direct cleanup. Review the revised export before handoff.

## Use from OpenCode

Run OpenCode from this repository to discover the skills in `.agents/skills/`. Use the examples as OpenCode chat prompts. [OpenCode skill discovery and loading](https://opencode.ai/docs/skills/)

```text
@comfyui-game-asset Create a moss-covered stone golem with amber eyes.
@combine-glb-animations Combine idle.glb and walk.glb into animated.glb.
@game-asset-review Appraise ./green-troll/animated.glb against ./green-troll/reference.png. Check the 20,000-triangle budget and all seven clips.
@blender-mcp-asset-cleanup Fix the jump landing in ./green-troll/animated.glb and export a separate GLB.
```

To use the skills from other OpenCode projects, run this from the repository root.

```bash
skill_dir="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills"
mkdir -p "$skill_dir"
cp -a .agents/skills/. "$skill_dir/"
```

For a separate Codex installation, copy the same skill directories to `${CODEX_HOME:-$HOME/.codex}/skills`. Keep each directory intact so its scripts, workflow templates, and references are available. Keep generation and bundling installed alongside each other to bundle clips automatically.

## Requirements

- **Generation** requires a reachable ComfyUI server with the [Linux VecShape and UltraTex setup](../linux/README.md#install-vecshape-and-ultratex-in-comfyui) and its models. The runner defaults to `http://127.0.0.1:8188`. Use `--base-url` to point to a different ComfyUI address.
  - Prompt generation and automatic clay generation use the BF16 Qwen Image 2.1 files from the repository's [model manifest](../linux/assets.json). Supply `--image` with `--clay` or `--skip-clay` to use references you already have.
  - Rigging and animation also require SkinToken and UniMate, their model files, a headless Blender installation for those nodes, and the SkinToken input/output adapter that provides `LocalSkinTokenLoadMesh` and `LocalSkinTokenResult`. The base PixelArtistry setup covers the mesh and texture stages. Follow the [tested SkinToken setup](https://github.com/vesanieminen/AI-box/blob/749a8de/system/comfyui/skintoken/README.md) and [UniMate setup](https://github.com/vesanieminen/AI-box/blob/749a8de/system/comfyui/unimate/README.md) for the extended runtime and pinned revisions. [SkinToken adapter source](https://github.com/vesanieminen/AI-box/tree/749a8de/system/comfyui/ultratex/skintoken_io)
  - The runner adds framing and asks Qwen for a transparent background. Use `--raw-image-prompt` to send the prompt verbatim. Repeat `--animation NAME=PROMPT` and add `--combine` for a custom bundled set.
- **Bundling** runs locally with Python 3 and the GLBs.
- **Review** can check GLB metadata with Python 3. Use Blender or the target engine for visual and playback verification. Blender MCP is optional for review.
- **Cleanup** uses an active Blender MCP connection to edit the asset in its Blender scene. [Blender MCP connection guide](../.agents/skills/blender-mcp-asset-cleanup/references/connection.md)
