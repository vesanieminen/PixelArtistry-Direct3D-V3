"""Use EGL for the pinned UltraTex renderer in the headless Linux image."""
from pathlib import Path
import sys

renderer = Path(sys.argv[1])
source = renderer.read_text()
original = "moderngl.create_standalone_context(require=330)"
replacement = 'moderngl.create_standalone_context(require=330, backend="egl")'
if source.count(replacement) == 1 and original not in source:
    raise SystemExit(0)
if source.count(original) != 1 or replacement in source:
    raise SystemExit(f"Unexpected UltraTex renderer in {renderer}")
renderer.write_text(source.replace(original, replacement))
