# Blender MCP connection

Discover Blender tools in the current session. Common names are `get_scene_info`, `execute_blender_code` and `look`. The current MCP for Blender exposes these when its server and Blender add-on are both connected.

For setup or diagnostics, see the [MCP for Blender documentation](https://github.com/ahujasid/mcp-for-blender#readme). In the Blender instance holding the asset, start the add-on connection and confirm that the MCP client points at that instance. Keep the add-on bound to loopback. For a remote Blender instance, use an SSH tunnel to loopback. A Blender process bundled in a ComfyUI container does not imply a running MCP add-on.

An attached GLB is a file, and it may need importing into an isolated Blender scene before inspection. If the connected Blender runs on another machine, make the asset available on that machine before passing a file path to Blender.
