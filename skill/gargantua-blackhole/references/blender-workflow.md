# Construction workflow in bpy

`scripts/build_blackhole.py` runs these steps. Each one names the function to change.

| # | Step | Function | Key API |
|---|---|---|---|
| 1 | Empty file | `build()` | `bpy.ops.wm.read_factory_settings(use_empty=True)` |
| 2 | Shell mesh, 2402 verts | `geometry.make_shell` | `bmesh.ops.create_cube`, `subdivide_edges(cuts=9)`, Subsurf applied via the depsgraph |
| 3 | Lens material | `materials.lens_material` | `ShaderNodeBsdfRefraction` |
| 4 | 64 nested shells | `geometry.make_lens` | `GeometryNodeDuplicateElements`, `ScaleInstances`, `RealizeInstances` |
| 5 | Black centre | `geometry.make_horizon` | UV sphere, emission strength 0 |
| 6 | Checker stand-in | `geometry.make_standin_disk` | annulus, hidden in the final render |
| 7 | Disk volume | `geometry.make_disk_domain`, `materials.disk_material` | `ShaderNodeEmission` + `ShaderNodeVolumeAbsorption` |
| 8 | World and camera | `lighting.setup_world`, `lighting.setup_camera` | 300 mm, no lamps |
| 9 | Cycles, colour | `rendering.configure_cycles`, `configure_color` | bounces = 2 x shells |
| 10 | Compositor | `rendering.configure_compositor` | Glare, Blur, Hue/Saturation |
| 11 | Checks, save, render | `rendering.validate_scene`, `render_still` | `save_as_mainfile`, `render.render` |

## Work in this order

1. **Get the lens right on the checker first.** It renders in about 10 s on 4 CPU cores:

       blender -b --factory-startup --python scripts/build_blackhole.py -- \
         --stage lens --render lens.png --res 640x360 --samples 8 \
         --elevation 6 --roll 0 --center 0 0 --frame-width 30

   Expect a black disc, the far side of the checker arched over it, and a thinner arc below.
2. **Then turn on the volume** at 640x360 and 8 samples (about 45 s on 4 cores).
3. **Tune one thing at a time** with `--disk '{"contrast": 2.4}'`; keys are listed in `materials.DISK`.
4. **Render large only at the end.** Cost grows linearly with pixels x samples.

## Tutorial steps that need a different approach in a script

| In the tutorial | In bpy | Why |
|---|---|---|
| Shift+Alt+S (To Sphere) | set every vertex to the mean radius | identical result, no edit mode |
| Scale the lens down by eye | `LENS_SCALE = 0.4` | keeps the disk at a workable radius of about 10 |
| Rotate the view to frame the shot | `setup_camera(frame_width, elevation, roll, center)` | framing is explicit and repeatable |
| Musgrave Texture | `Graph.musgrave` on Noise Texture | Musgrave was removed in Blender 4.1 |
