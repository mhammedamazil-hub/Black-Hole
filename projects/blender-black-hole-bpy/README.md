# Blender Black Hole — bpy reproduction + Agent Skill

A tested, headless, pure-`bpy` reproduction of Alaskan FX's
[“Create Realistic Black Holes in Blender”](https://youtu.be/XWv1Ajc3tfU)
tutorial (Gargantua-style gravitational lensing + volumetric
accretion disk), packaged as a reusable Agent Skill.

![final render](project/renders/blackhole-final.png)

## What is in here

```
projects/blender-black-hole-bpy/
├── blender-black-hole-bpy/          # the installable Agent Skill
│   ├── SKILL.md                     # triggers, quick-start, troubleshooting
│   ├── references/                  # video-analysis, scene/shader/lighting/bpy refs
│   ├── scripts/                     # build_blackhole.py + geometry/materials/
│   │                                #   lighting/rendering/validate (modular)
│   └── examples/example_usage.md
├── project/
│   ├── blackhole.blend              # canonical scene (final profile:
│   │                                #   64 shells, 1080p, 128 spp settings)
│   └── renders/blackhole-final.png  # real Cycles render (see Rendering note)
├── tests/                           # test_scene.py, test_render.py (pytest/bpy)
├── build_blackhole.py               # project wrapper → skill entry point
└── requirements.txt                 # bpy==4.2.23 + pytest (headless testing)
```

Repo root also carries `.github/workflows/` (`test-blender.yml`,
`build-release.yml`) — GitHub only runs workflows from the root.

## Render this yourself

Real Blender ≥ 4.2 LTS:

```bash
blender -b --python blender-black-hole-bpy/scripts/build_blackhole.py -- \
  --profile final --blend project/blackhole.blend \
  --render project/renders/blackhole-final.png
```

Headless without a Blender install (pip wheel, needs X11/GL libs):

```bash
pip install -r requirements.txt
python build_blackhole.py --profile preview --render /tmp/bh.png
python -m pytest tests -q
```

> **Rendering note (honesty):** the committed `blackhole-final.png`
> was rendered in a 2-core CPU sandbox at 960×540, 32 shells,
> 32 samples (compositor on). The saved `.blend` carries the full
> tutorial `final` profile (64 shells, 1920×1080, 128 spp) —
> rendering that on CPU takes hours; on GPU it is minutes. The
> exact release-render command is in the GitHub Release notes.

## How it works (30-second version)

- **Lens**: 64 nested refractive shells (Geometry Nodes instances,
  denser toward the centre). Each shell's IOR falls off with
  radius, so straight Cycles rays bend cumulatively — the
  tutorial's discrete fake of gravitational lensing. Light-path
  bounces are set to 2× the shell count (the tutorial's key tip).
- **Event horizon**: black occluder sphere (Emission, strength 0).
- **Accretion disk**: a volume box — Emission (gold→red, radial ×
  height masks × spiralled fractal noise) plus a dark-brown
  Absorption layer — shot at 8° on a 300 mm lens, black world,
  no lights. Compositor adds Glare + a tight bloom and a wide
  blue-shifted bloom.

Full reverse-engineering, with every tutorial constant marked
*exact* vs *estimated*: `blender-black-hole-bpy/references/video-analysis.md`.

## Install the Agent Skill

`blender-black-hole-bpy/` is a standard Agent Skills directory
(`SKILL.md` + `scripts/` + `references/`, no video needed):

- **Claude Code**: `npx skills add mhammedamazil-hub/Black-Hole --skill blender-black-hole-bpy`
  or copy the folder to `~/.claude/skills/`.
- **Codex**: copy to `~/.codex/skills/blender-black-hole-bpy`.
- **Any Agent-Skills host**: copy the folder; see its `SKILL.md`.

## CI / releases

- `test-blender.yml` — on every push/PR: (1) downloads Blender
  4.2 (cached) and builds + validates + renders the *test*
  profile headlessly; (2) pip-`bpy` job runs the pytest suite.
- `build-release.yml` — on `v*` tags / manual dispatch: builds
  the skill zip, project zip, source zip and the final PNG as
  release artifacts (see the GitHub Release for the actual files).

## Verification status

- Blender 4.2.23 LTS (pip `bpy`) in this sandbox: scene builds,
  validates (`validate.py`: all checks PASS), tests pass
  (6/6 pytest), real Cycles renders produced and inspected.
- Video download was blocked by sandbox egress (YouTube not in
  the allowed host list); analysis used the full caption
  transcript via the installed `watch` skill's evidence path.
  Details: `references/video-analysis.md` → “Sandbox verification log”.
- GitHub Actions: [`test-blender` run 51603601957](https://github.com/mhammedamazil-hub/Black-Hole/actions/runs/51603601957)
  **passed both jobs** — official Blender 4.2 binary build +
  validate + render, and the pip-`bpy` pytest suite. Nothing here
  claims a run that did not happen.
