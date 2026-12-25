# Lighting, camera, rendering and compositing

## Light
The disk is the only light source. There are no lamps.

The world is black in the tutorial (STATED). `setup_world` keeps a warm 0.003 for the tutorial lens
(ADDED): invisible directly, but the halo amplifies it into the ring. What feeds the ring in the original
is unknown. `--stars 8` adds a procedural star field (ADDED). The world is sampled with the refracted ray, so stars
are drawn out into arcs around the hole. `--stage sky --stars 8` renders only the lens and the stars.

## Camera
300 mm (STATED). `setup_camera` places it at `frame_width * 300 / 36`, so `frame_width` scene units fill
the frame, and sets the clip range from that distance. The default framing copies the thumbnail: elevation
3 degrees, roll 11.7, hole at 22.8 % right of centre, ring radius 17.8 % of the frame width (ESTIMATED).

## Cycles

| Setting | Value | Status |
|---|---|---|
| Max and transmission bounces | 2 x shells = 128 | STATED |
| Samples / noise threshold | 128 / 0.1 | STATED; 64 samples also suggested |
| Volume step rate / max steps | 0.1 / 64 on the 60x cube; 0.25 / 64 on the cylinder | STATED / ADDED |
| Volume bounces | 0, there is no scattering | follows from the material |
| Denoise in render settings, not in the compositor | on | STATED |
| Biased volume marching on Blender 5.x | `cycles.volume_biased = True` | author's Patreon note |

## Colour
Filmic, Medium High Contrast (STATED). Do not switch to AgX without retuning the emission.

## Compositor (HD pixel sizes, scaled with resolution)

| Node | Values | Status |
|---|---|---|
| Glare, Streaks, high quality | modulation 0, fade 0.86, angle 0 deg, strength 0.06, threshold 2 | fade and angle SEEN; strength and threshold ESTIMATED |
| Gaussian 50 px, Mix Add | factor 0.1 | STATED |
| Gaussian 750 px, Hue/Saturation/Value, Mix Add | hue 0.05 (orange to blue), factor 0.105 | structure STATED, numbers ESTIMATED |

Blender 5.x renamed the plumbing: `scene.compositing_node_group` replaces `scene.node_tree`, a Group Output
replaces Composite, and glare/blur types are menu sockets. `configure_compositor` handles both.

## Cost on 4 CPU cores (measured, Blender 4.5.18)

| Render | Time |
|---|---|
| Checker lens test, 640x360, 8 samples | about 12 s |
| Full scene, 640x360, 8 samples | about 45 s |
| Full scene, 960x540, 8 samples | about 100 s |
| Full scene, 1920x1080, 22 samples, threshold 0.03 | 893 s (15 min) |
| Geodesic lens, 1280x720, 14 samples, threshold 0.03 | 180 s |
