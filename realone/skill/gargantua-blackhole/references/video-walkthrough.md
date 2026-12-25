# Video walkthrough: what the tutorial actually does

Source: `create-a-realistic-blackhole.mp4`, 36:37, 640x360, 23.98 fps (Alaskan FX tutorial, recorded in
Blender 3.5). Reviewed from one frame every 8 s over the whole video, one per second over the opening
32 s, selected full-size frames of the compositor, and a local speech transcript (faster-whisper
tiny.en; expect mis-heard words). It was not inspected frame by frame.

## Timeline

| Time | Step |
|---|---|
| 00:00-00:32 | Showcase renders (the animation to match, see below) |
| 00:32-01:18 | Intro |
| 01:18-01:46 | Cycles, GPU, 128 samples, Filmic + Medium High Contrast, delete light |
| 01:46-02:57 | Idea: many nested refracting spheres bend straight rays into curves |
| 02:57-03:39 | Shell: cube, subdivide 9 cuts, To Sphere, shade smooth, subsurf 1 applied, To Sphere, name `shell` |
| 03:44-04:45 | Geometry Nodes: Transform (scale 0.8), Geometry to Instance, Duplicate Elements (Integer 64) |
| 04:45-05:35 | Instance scale = (index / (64 / 4.25)) ^ 2.5 + 1 |
| 06:03-06:43 | Realize Instances, Set Shade Smooth, Set Material |
| 07:04-09:25 | Stand-in disk: extruded circle, emission + checker, spherical-coordinate mapping |
| 09:30-10:20 | Refraction BSDF; total and transmission bounces 128 |
| 10:25-12:30 | IOR: length, subtract 1.4, power -0.5, divide by shell count; Layer Weight (blend ~0.9) + Color Ramp kills edge artifacts |
| 12:30-13:25 | Power 2, multiply 2.8, power 1.74, multiply ~22 |
| 13:28-14:00 | Black core: small UV sphere, emission strength 0 |
| 14:30-15:30 | Halo: length -> Map Range From 2.37..4, To 2..1 -> refraction colour |
| 15:36-16:30 | Scale lens down, camera 300 mm, set clip range |
| 16:40-17:25 | World black; cube scaled 60x in X/Y = `accretion disk`, Copy Rotation from stand-in, emission volume |
| 17:30-19:20 | Donut mask: length -> Map Range (From ~0.67..10) -> Float Curve -> Power |
| 19:30-21:30 | Height mask: Z -> multiply -> absolute -> Map Range (+-0.1) -> Float Curve; `Thickness` group |
| 22:00-22:40 | Multifractal Musgrave drives thickness (Map Range 0.2..4) |
| 22:48-24:20 | Spherical coords; vector multiply Z by 2; theta ^ -1.2 (`twist` group) |
| 24:40-26:00 | Spiral: phi + radius ^ 0.5 mapped 0..5, plus a group input for random rotation |
| 26:16 | Volume step rate 0.1, max steps 64 |
| 27:00-28:40 | Duplicate noises: large scale + very fine, Power for contrast, small Add, multiply ~25 |
| 29:00-30:30 | Absorption copy of the mask: other offsets, wider fall-off, dark brown, Add Shader |
| 30:40-31:20 | Golden-red emission colour; noise Z compression 6 |
| 32:24-33:40 | Compositor streaks |
| 34:00-35:25 | Two blurred Add layers |
| 35:28-36:00 | Final render (7 min per frame on his machine, as shown in the render window) |

## Compositor values read from the screen

| Node | Value |
|---|---|
| Glare | Streaks, High, iterations 3, colour modulation 0, mix -0.82, threshold 0.74, streaks 4, angle 0 deg, fade 0.86-0.90 |
| Soft glow | Gaussian 50 x 50 px, Mix Add, factor ~0.12 |
| Wide haze | Gaussian ~750 px, Hue/Saturation/Value, Mix Add, factor ~0.1 |
| Sampling | noise threshold 0.1, 128 samples, denoise on |

The scripts use the fade and angle from this table. Streak strength and threshold stay at 0.06 / 2.0
because this rebuild's disk has a different linear brightness, so the screen values would not transfer 1:1.

## The animation in the opening

- Hero shot (07-14 s): disk rising to the right about 12 deg, hole right of centre, ring radius about 18 %
  of frame width. The camera barely moves; the disk streaks flow slowly.
- Other shots: distant establishing view (03-06 s, 27-31 s), arc close-up (15-21 s), edge-on skim (22-26 s).
  `animate.py` reproduces the hero shot only.
