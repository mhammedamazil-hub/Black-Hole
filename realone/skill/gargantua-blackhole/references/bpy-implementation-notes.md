# bpy implementation notes

## Runs headless
- `bpy.ops` is used only for `read_factory_settings`, `save_as_mainfile` and `render.render`. Meshes, nodes
  and objects are created through `bpy.data` and `bmesh`, so no window or context override is needed.
- Pass script arguments after `--`; Blender ignores everything behind it.
- Use `--factory-startup` so user preferences and add-ons cannot change the result.

## API differences handled in the code

| Area | 4.2 - 4.5 | 5.x | Where |
|---|---|---|---|
| Compositor tree | `scene.use_nodes`, `scene.node_tree` | `scene.compositing_node_group` | `configure_compositor` |
| Compositor output | `CompositorNodeComposite` | `NodeGroupOutput` with an Image socket | `configure_compositor` |
| Glare and blur type | node properties | menu sockets (`"Streaks"`, `"Gaussian"`) | `choose()` |
| Mix in the compositor | `CompositorNodeMixRGB` before 4.5, `ShaderNodeMix` in 4.5 | `ShaderNodeMix` | `add()` |
| Volume integrator | biased ray marching only | unbiased by default, `volume_biased = True` restores it | `configure_cycles` |
| Musgrave | removed in 4.1 | removed | `Graph.musgrave` |

Tested by building and rendering on 4.2.23 LTS, 4.5.18 LTS and 5.1.2.

## Pitfalls met while building this

- `bpy_prop_collection` slices do not accept a step. Index with `range(0, n, step)`.
- A Color Ramp colour may exceed 1. The lens depends on that.
- `ShaderNodeMix` has one socket set per data type. For colours use inputs 6 and 7 and output 2; for floats
  inputs 2 and 3 and output 0.
- Custom normals must face the incoming ray. Multiply by `1 - 2 * Backfacing`, or refraction returns black
  when a ray leaves a shell.
- A first point above 0 in the emission fall-off fills the shadow with light, because captured rays
  are amplified before they reach the horizon.
- Cycles step size is `0.1 * mean(bounding box sides) * step_rate`. Changing the domain changes quality.
- `to_mesh()` data belongs to the evaluated object. Read it before the next depsgraph update.

## Extending
- **Animation:** keyframe `Disk Stand-in` rotation. The disk follows through Copy Rotation. For drifting
  gas, keyframe the `Random Rotation` input of the `spiraling` groups by a small amount.
- **New lens:** add a branch in `lens_material` that outputs an IOR socket. Validate it on the checker first.
- **Other shell counts:** pass `--shells N`. Bounces, lens strength and halo follow automatically.
