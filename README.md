# Black-Hole

Reverse-engineering a Blender black-hole tutorial
([Alaskan FX — *Create Realistic Black Holes in Blender*](https://youtu.be/XWv1Ajc3tfU))
with Blender's native Python API (`bpy`), and publishing the result
as a tested project + a reusable Agent Skill.

## Deliverables

| Path | What |
|---|---|
| [`projects/blender-black-hole-bpy/`](projects/blender-black-hole-bpy/) | Full project: modular `bpy` builder, saved `blackhole.blend`, real final render, tests |
| [`projects/blender-black-hole-bpy/blender-black-hole-bpy/`](projects/blender-black-hole-bpy/blender-black-hole-bpy/) | The **`blender-black-hole-bpy` Agent Skill** (installable in Claude Code / Codex / other Agent-Skills hosts) |
| `.github/workflows/` | Headless Blender build/test/release pipelines on GitHub Actions |

```bash
# build + render (headless, Blender >= 4.2 LTS)
blender -b --python projects/blender-black-hole-bpy/blender-black-hole-bpy/scripts/build_blackhole.py -- \
  --profile final --blend projects/blender-black-hole-bpy/project/blackhole.blend \
  --render projects/blender-black-hole-bpy/project/renders/blackhole-final.png
```

Start at [`projects/blender-black-hole-bpy/README.md`](projects/blender-black-hole-bpy/README.md)
for the architecture, rendering honesty notes, and how the lensing
shells / volumetric disk / compositor stack map back to the tutorial.
Releases (skill zip, project zip, source zip, final PNG) are on the
[GitHub Releases page](https://github.com/mhammedamazil-hub/Black-Hole/releases).
