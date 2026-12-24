# Video analysis — reverse engineering notes

Source: **"Create Realistic Black Holes in Blender | Full Tutorial"**,
Alaskan FX, published 2023-04-21, length 36:37, video id `XWv1Ajc3tfU`
(427,806 views at analysis time). The creator notes an updated tutorial
(`vKm0E3q7WCI`) exists; this mission targets the linked video only.

## How the video was (and was not) inspected

- The sandbox blocks egress to `youtube.com`/`i.ytimg.com`, so
  `yt-dlp --dump-json` and the download failed with TLS EOF (verified,
  not assumed). The `watch` Agent Skill (bradautomates/claude-video,
  installed to `~/.agents/skills/watch` and verified) was set up;
  its local engine needs the same blocked downloads.
- Evidence used instead: the video page's **full caption transcript**
  (36 min, retrieved via the page fetch tool) — i.e. every narrated
  operation, constant and value, in order — cross-checked against the
  public description (links to the creator's Spherical/Cartesian
  coordinate node groups, Gumroad project file).
- Consequence: settings *spoken aloud* are **exact**; node-graph
  wiring that is only *shown* (dragged on screen, not narrated) is
  marked **estimated/reconstructed**. Nothing below invents a
  "visual inspection" that did not happen.

## Timeline of the tutorial workflow

| # | Step (paraphrased narration) | Key values |
|---|---|---|
| 1 | Switch to Cycles (GPU), samples 128; Filmic; look = Medium High Contrast; filmic/log check on; delete default light | samples **128** (exact) |
| 2 | Lens concept: discrete nested spheres bend straight rays a little each | — |
| 3 | Default cube → Subdivide 9 cuts → Shift-Alt-S To Sphere → Shade Smooth → Subdivision Surface 1, apply → To Sphere again. Rename **Shell** | 9 cuts, subdiv 1 (exact) |
| 4 | New cube → hide Shell → Geometry Nodes: Object Info(Shell) → Transform Geometry **scale 0.8** → Geometry→Instance → Duplicate Elements (Instance) amount **Integer 64**; Index → Divide **4.25** → Power **2.5** → Add **1** → Scale Instances; Realize Instances; Set Shade Smooth; Set Material. Rename object **Lens**. Save early ("things can get heavier") | 0.8 / 64 / 4.25 / 2.5 / +1 (exact, wiring order partly estimated) |
| 5 | Stand-in disk to lens: Circle, scale up (E S), Emission + darker Checker texture, Texture Coordinate scale lowered | — |
| 6 | Creator's downloadable **Spherical Coordinates** group: Cartesian (X,Y,Z) → Radius / Theta (angle above/below horizon) / Phi (rotation about Z); **Cartesian Coordinates** group converts back. Demo: remap radius→X, theta→Y, phi→Z + multiply Phi → radial texture | groups linked in description (not retrieved) |
| 7 | Lens material: delete Principled → **Refraction**. IOR controls bending (1 = none). Dark lines at IOR 1 ⇒ default 12 transmission passes insufficient for 64 shells ⇒ set **Transmission and Total to 128** | 128 (exact) |
| 8 | IOR shaping: TexCoord(Object)→VectorMath Length→…→ Add 1; Subtract **1.4** ("arbitrary-looking, fine-tuned"); Power **−0.5**; Divide by resolution/shell amount; (…Add node) Power **2** "squared falloff"; Multiply **2.8**; duplicated Power set **1.74**, Multiply **22** (values 1.7–1.8 fine) | constants exact; exact chain order **estimated** (see shader-reference) |
| 9 | Edge artefacts fix: **Layer Weight** (Facing, Blend **0.9**) → Color Ramp → Multiply into the IOR chain; white stop "pretty high, pretty close" to 1 | 0.9 (exact) |
| 10 | Centre not black ⇒ add UV sphere, smooth, shrink to ~**0.1**, Emission strength **0** occluder | 0.1/0 (scale interpretation estimated) |
| 11 | Halo ring: TexCoord→Length→**Map Range FromMin 2.37, FromMax 4**→Refraction Colour; "artificially amplify the light near the edge" | 2.37 / 4 (exact) |
| 12 | Scale Lens down "a bit" for workable scale. Camera **focal 300 mm** (telescopic), adjust clip start/end, line up view, render region on | 300 mm (exact) |
| 13 | Hide stand-in disk; World = absolute black | (exact) |
| 14 | Accretion volume: Cube → Edit Mode, scale X/Y only (Shift-Z) by ~**60**. Rename **AccretionDisk**. Copy Rotation constraint ← stand-in disk. Delete Principled → **Emission into Volume** | ~60 (exact) |
| 15 | Radial mask: TexCoord(Object)→Length→Map Range (closest ≈2-ish, farthest ≈**10**)→**Float Curve** donut→Emission Strength; optional Power sharpen. ("Volumes projected on surface" glitch ⇒ restart Blender.) | 10 (exact) |
| 16 | Height mask: Separate XYZ, Z × value → Absolute → Map Range FromMin **−0.1** … FromMax **0.1** (later adjusted) → Float Curve bell → multiply masks. Value node grouped as **Thickness** (×−1 copy into From Max) so one value drives all layers. Then thickness set "much larger", a second Multiply added, and a **Musgrave (Multi-fractal)** used to modulate thickness (Map Range 0.2–4 → 5–100, garbled) | −0.1/0.1 initial (exact); final estimated |
| 17 | Coordinate warp for noise: VectorMath Multiply **Z×2** (flatten) → Spherical → **Theta Power −1.2** (grouped as **Twist**) → Cartesian. Spiralling: Radius^**0.5** → Map Range (≈0…5) added to Phi, + group-input rotation offset ("randomise all our noise textures"). Group later renamed **Spiraling** | −1.2, 0.5, Z×2 (exact) |
| 18 | Volume render settings: Volumes **Step Rate 0.1**, **Max Steps 64** | exact |
| 19 | Noise detail: duplicated noise setup (Ctrl-J join, Ctrl-Shift-D duplicates keep links); Math Multiply of the two noises; large-scale noise (Dimension lowered) × very-high-detail small noise (Scale high, Dimension →~0); Power = contrast; "add a little to both so no zero-emission areas"; final Multiply ~**25** ("laughably huge… more like 25") | ~25 (exact) |
| 20 | Absorption copy (Shift-D): **Volume Absorption** into density, colour dark brown; wider falloff radius; Z mask thinner than emission; noise coords compressed **Z×6** (both textures); emission colour "kind of gold and red". Absorption ≈2× faster than scattering | Z×6 (exact) |
| 21 | Creator tweaks everything for days; suggests adding a medium noise, changing step rate… | — |
| 22 | Compositor tips: **noise threshold ~0.1** (0.5 OK for animation), samples can drop to **64**, use render-layer **Denoising** not a denoise node. **Glare: Streaks, Quality High, Colour Modulation 0, Mix low, Threshold lowered, Fade lowered slightly**, OpenCL on (GPU). **Blur Gaussian ~50 px → Mix Add, Factor ~0.1**. Duplicate: **Blur ~750 px** → **Hue/Saturation/Value** shifted so bloom goes blue → Add. Exposure/gamma optional. | 50 px / 0.1 / 750 px (exact) |

Framing at the end is a 4K-quality still / short shots of Gargantua
from several angles. No camera animation in the tutorial; spiral
motion is possible by animating the *Spiraling* group input (the
creator's low-level tip; `**#frame/100**` drivers are a community
extension).

## Credits the creator states

- Lens-shell technique originally learned from **Samuel Krug**,
  who himself learned it elsewhere ("this has been around on the
  internet for a while"). The shells are a discrete refraction
  fake, **not** the custom geodesic renderer used for *Interstellar*.

## What we could not verify

- Exact on-screen wiring of the IOR tail chain (steps 8) and the
  Thickness/Musgrave modulation (16) — rebuilt into equivalent,
  documented maths (see `shader-reference.md`).
- The downloadable Spherical/Cartesian node groups (step 6) —
  rebuilt from the described maths.
- Exact Float Curve point positions and noise scales (shown, not
  spoken) — tuned estimates, listed per-file in the build config.

## Sandbox verification log (honest)

- `watch` skill: installed with
  `npx skills add bradautomates/claude-video -g --skill watch -y --agent '*'`
  → verified at `~/.agents/skills/watch/SKILL.md` (+ bundled scripts).
- `yt-dlp` (2026.12.12, via pip venv) + `ffmpeg` (imageio-ffmpeg
  binary): installed and version-verified.
- Video download/frames: **failed** — sandbox egress allows only
  GitHub/PyPI/npm; `yt-dlp` to youtube.com dies with TLS EOF.
  Subtitle-track evidence was obtained via the page transcript
  instead (above). No frames were extracted; none are claimed.
- Blender: official tarball host also blocked, so we used the
  official PyPI wheel `bpy==4.2.23` (Blender 4.2 LTS) — the same
  version CI installs — plus locally-built stub X11/GL libraries
  because apt is blocked in the sandbox. Real Cycles CPU renders
  were produced and inspected (see project README).
