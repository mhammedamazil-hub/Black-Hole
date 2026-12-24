---
name: blender-black-hole-bpy
description: Build a cinematic Interstellar-style black hole in Blender with pure bpy — nested refractive Geometry-Nodes shells for gravitational lensing, a black event-horizon occluder, and a volumetric emission+absorption accretion disk with spiralled noise — then validate and render it headlessly on CPU. Activate when asked to create, reproduce, tweak or render a Blender black hole / accretion disk / Gargantua-style scene via Python, or to turn a black-hole tutorial into a .blend + PNG.
license: MIT
metadata:
  version: "1.0.0"
---

# Blender Black Hole (bpy)

Reproduce the workflow of Alaskan FX's *"Create Realistic Black Holes in
Blender"* (36:37) as pure `bpy` — no GUI, no mouse automation. The scene
is: **64 nested refractive shells** (Geometry Nodes) that bend light
progressively toward the centre, a **black occluder sphere** as the event
horizon, and a **volumetric accretion disk** (Emission + Absorption
volumes driven by radial/height masks and spiralled fractal noise),
shot on a **300 mm telescopic camera** with a Glare/blur-bloom compositor.

You do **not** need to watch the video. Everything load-bearing is in
this skill: `scripts/` builds it, `references/` explains it.

## When to activate

- "Make a black hole in Blender with Python / bpy / headless"
- "Reproduce that Interstellar/Gargantua Blender tutorial"
- "Render/validate a .blend black-hole scene in CI"

Do not use for: real general-relativistic ray tracing (this is the
tutorial's shell approximation — see *Limitations*), Three.js/WebGL
lookalikes, or 2D image fakery.

## Requirements

- **Blender ≥ 4.2 LTS** (tested: 4.2.23 LTS; works on 4.x. The legacy
  compositor stack is skipped with a warning on Blender ≥ 5).
- Or the pip wheel for scripting without a Blender install:
  `pip install bpy==4.2.23` (+ system X11/GL libraries on Linux:
  `libxrender1 libxfixes3 libxi6 libxkbcommon0 libgl1 libsm6 libxxf86vm1`).
- CPU rendering is the default (`device="CPU"`) and CI-safe; use
  `--device GPU` only on a machine that actually has a compatible GPU.
- No other Python dependencies; everything is stdlib + `bpy`.

## Install this skill

- **Claude Code**: copy/symlink this directory to
  `~/.claude/skills/blender-black-hole-bpy`, or from the repo:
  `npx skills add <owner>/<repo> --skill blender-black-hole-bpy`.
- **Codex**: copy to `~/.codex/skills/blender-black-hole-bpy` (or install
  via `$skill-installer` from the skill's GitHub URL).
- **Other Agent-Skills hosts**: copy this directory anywhere the host
  loads skills from; `SKILL.md` + `scripts/` + `references/` are
  self-contained.

## Quick start

```bash
# headless build + save .blend + render (real Blender)
blender -b --python scripts/build_blackhole.py -- --profile final

# fast preview / CI smoke test
blender -b --python scripts/build_blackhole.py -- --profile test \
    --blend /tmp/bh.blend --render /tmp/bh.png

# same thing with the pip wheel (no Blender binary needed)
python scripts/build_blackhole.py --profile preview --render out.png

# validate a built scene (exit code != 0 on failure)
blender -b --python scripts/validate.py -- --blend project/blackhole.blend
```

Profiles: `test` 320×180/8 shells/8 samples · `preview`
854×480/16/16 · `final` 1920×1080/**64 shells/128 samples** (tutorial
settings). Overrides: `--shells --samples --resolution --device
--no-compositor --animate-spiral`.

## How it is constructed (one paragraph each)

**Lens** — `geometry.create_lens_object()`: a hidden unit-sphere *Shell*
object is instanced by Geometry Nodes (`Geometry to Instance` →
`Duplicate Elements`, amount = shell count, domain INSTANCE) and each
instance scaled by `0.8 · (1 + 4.25·t^2.5)`, `t = Index/(count−1)`, then
realised, shade-smoothed and given the lens material. Shells are dense
near the centre, sparse outside — exactly the tutorial's distribution.
The *Lens* object is then scaled 0.68 (the tutorial scales it down
before framing).

**Lens shader** — `materials.make_lens_material()`: a bare Refraction
BSDF. Object-coordinate length `L` drives IOR:
`1 + (2.8/7)·(max(L−1.4,0.05)^−0.5 − 0.55)`, attenuated at silhouettes
by a LayerWeight facing ramp (blend 0.9), so IOR ≈ 2.5 at the horizon
and ≈1.01 on the outer shell. A Map Range of `L` (2.37→4) tints the
refraction colour 1→1.35 for the photon-ring halo. **Transmission and
total light-path bounces must be `2 × shell count`** (128 for 64
shells) or you get dark banding artefacts — the single most common
failure in this build.

**Event horizon** — a sphere (r=1.25) with an Emission shader at
strength 0: a pure black occluder that stops stray bounces.

**Accretion disk** — `materials.make_accretion_material()`: a flat box
whose *volume* is Emission + Absorption (`Add Shader` into Volume).
Emission density = radial donut mask (Map Range + Float Curve) ×
height mask (signed Z through a symmetric *Thickness* group) ×
spiralled large×small fractal noise × 14. Colour ramps gold→red with
radius. Absorption repeats the stack wider/thinner with Z-compressed
(dark-brown) noise so lanes self-shadow. Noise coordinates pass through
the *Spiraling* group (spherical→Cartesian warp you can rebuild from
`references/shader-reference.md`): Z flattened ×2, `Theta^−1.2`, azimuth
advanced by `√r` — giving the radial streaks.

**Camera/world/render** — world black, no lights (the disk is the light
source), 300 mm lens at 6.5° elevation. Cycles, Filmic, Medium High
Contrast, adaptive sampling (threshold 0.01) + denoising, volume step
rate 0.1, volume max steps 64. Compositor: Glare (Streaks/High,
subtle) → add Gaussian blur ≈50 px @0.06 → add Gaussian blur ≈750 px
hue-rotated to blue @0.035 (sizes scale with resolution).

## Validate before you claim success

```bash
blender -b --python scripts/validate.py -- --blend <file>.blend
python -m pytest ../tests -q     # with pip bpy installed
```

Validation asserts: all objects/materials/groups exist, GN node chain
present, bounces = 2×shells, volume settings, 300 mm camera, CPU
device, compositor built — and tests render a tiny real PNG.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Dark bands/stripes inside the lens | Bounces too low: set transmission **and** total to `2 × shells` (128 @ 64). |
| Centre washed out white | Compositor bloom too strong, or emission ×25 with no absorption. Drop large-blur mix to ~0.08, check absorption layer is connected to Volume. |
| Disk is a smooth pancake, no detail | Noise contrast/floor: keep shaped-noise gain, raise `emission_small_scale`, render ≥32 samples (denoiser smears at 12). |
| No disk above/below the black hole | Elevation too high (>15° turns the disk into a top-down oval) or IOR too weak. Use ~8° and the default IOR chain. |
| `bpy` import: `libXrender.so.1 missing` | Install the Linux X11/GL libraries listed under Requirements. |
| Musgrave node errors | Blender ≥4.0 removed it; the builder falls back to Noise Texture automatically. |
| Compositor missing on Blender 5 | Legacy compositor replaced; builder skips it and renders raw. Pin 4.2 LTS for the exact look. |
| Render extremely slow on CPU | Reduce shells/samples via profile, keep adaptive sampling on. 64 shells @1080p/128 spp is a GPU-class render. |

## Limitations (honest approximations)

- Shell refraction is a *gradient-index fake* of gravitational
  lensing, not geodesic ray tracing. It reproduces the tutorial's
  look, which is itself an approximation of *Interstellar*'s result.
- Several tutorial constants are narrated over a busy screen and
  could not be read frame-accurately in our sandbox (YouTube/yt-dlp
  egress was blocked; analysis used the video's full caption track).
  Where a chain was garbled we rebuilt the mathematically equivalent
  form and flagged it **estimated** in `references/video-analysis.md`.
- The downloadable Spherical/Cartesian coordinate node groups from the
  video description were not retrievable; ours are rebuilt from the
  described maths and produce the same warp.

## Reference map

- `references/video-analysis.md` — timestamped, per-step reverse
  engineering with exact-vs-estimated flags.
- `references/scene-construction.md` — objects, scales, GN tree.
- `references/shader-reference.md` — every material, mask and group.
- `references/lighting-reference.md` — world/camera/render/compositor.
- `references/bpy-implementation.md` — API notes, version pitfalls.
- `examples/example_usage.md` — copy-paste command recipes.
