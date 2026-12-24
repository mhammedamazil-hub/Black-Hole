# bpy implementation notes

How the GUI tutorial maps to the Python API, and the version
traps we hit (all verified on Blender 4.2.23 LTS via the pip
wheel; the official binary path is used in CI).

## Module layout (skill `scripts/`)

| File | Contents |
|---|---|
| `build_blackhole.py` | `Config` + profiles, orchestration, CLI (parses argv after `--` when launched by `blender -b --python`) |
| `geometry.py` | Shell source, Lens Geometry-Nodes tree, event horizon, stand-in disk, disk box, `clear_scene()` |
| `materials.py` | Lens/horizon/stand-in/accretion materials + Spherical/Cartesian/Thickness/Spiraling node groups |
| `lighting.py` | Black world, 300 mm camera placement (`to_track_quat`) |
| `rendering.py` | Cycles settings (bounces sized to shell count), compositor stack |
| `validate.py` | Headless assertions; non-zero exit on failure |

Launch robustness: every entry script inserts its own directory
into `sys.path` first, so `blender -b --python …/build_blackhole.py`,
plain `python …/build_blackhole.py` (pip bpy), and the project
wrapper `projects/…/build_blackhole.py` all work unchanged.

## API specifics that differ from GUI intuition

- **Geometry Nodes**: node types are
  `GeometryNodeGeometryToInstance`, `GeometryNodeDuplicateElements`
  (property `domain = "INSTANCE"`), `GeometryNodeScaleInstances`
  (a scalar Math output may be linked straight into the Vector
  Scale socket — Blender broadcasts it), `GeometryNodeInputIndex`,
  `GeometryNodeRealizeInstances`, `GeometryNodeSetShadeSmooth`,
  `GeometryNodeSetMaterial`. The GN Math node is created as
  `ShaderNodeMath` on 4.2 (we try `FunctionNodeMath` /
  `GeometryNodeMath` first and fall back). Group I/O uses the
  4.x `interface.new_socket(...)` API; output node type is
  `NodeGroupOutput`.
- **Shell source visibility**: the Shell object has
  `hide_render=True` (tutorial hides it) — Object Info in GN
  still evaluates it. Do not delete it.
- **Shader node groups**: Group Input sockets have no
  `default_value` in 4.x; set defaults on the *interface* items
  (`group.interface.items_tree`). Instance-side defaults
  (e.g. a Spiraling node's Rotation Offset) are set on the group
  node's own inputs after `node_tree` assignment.
- **Float Curve**: `mapping.curves[0].points.new(x, y)` adds
  points (there is no `.add()`); `point.location` + `handle_type`.
- **Musgrave**: removed in Blender 4.0. `ShaderNodeTexMusgrave`
  raises; `materials.add_noise_texture()` falls back to
  `ShaderNodeTexNoise` (Detail/Roughness), keeping wiring intact.
- **Compositor**: `scene.use_nodes` + `CompositorNodeRLayers/
  Glare/Blur/MixRGB/HueSat/Composite/Viewer` is the ≤4.4 API.
  Blender 5 replaced it; `setup_compositor()` catches this and
  warns instead of crashing.
- **View transform**: assigning `"Filmic"` / look
  `"Medium High Contrast"` is wrapped in try/except — builds
  without Filmic (AgX-only) keep their default instead of dying.
- **Applying modifiers / scales headless**: set
  `bpy.context.view_layer.objects.active` before
  `bpy.ops.object.modifier_apply(...)` /
  `transform_apply(...)`; both work under `blender -b` and pip bpy.
- **Cycles**: `scene.cycles.device = "CPU"` default (CI-safe).
  `volume_step_rate` / `volume_max_steps` live on `scene.cycles`.
  Adaptive sampling: `use_adaptive_sampling` +
  `adaptive_threshold`.
- **Saving**: `bpy.ops.wm.save_as_mainfile(filepath=abspath)` —
  always absolutise, relative paths resolve against the process
  CWD which differs between `blender -b` and pip launches.

## Testing

- `tests/test_scene.py` — builds the test profile in memory;
  asserts objects, GN chain, bounce counts, materials/groups,
  camera/world/render settings, and a .blend save/reopen round-trip.
- `tests/test_render.py` — renders 160×90 @4spp and checks the PNG
  signature/size.
- Both run under pytest (pip bpy) **and** as
  `blender -b --python tests/<file>.py`.
- `scripts/validate.py` is the stricter gate used in CI against
  the saved .blend (including compositor presence).
