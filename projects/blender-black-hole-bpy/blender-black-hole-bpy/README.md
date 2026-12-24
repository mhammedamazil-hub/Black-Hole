# blender-black-hole-bpy (Agent Skill)

A standard-layout Agent Skill that builds an *Interstellar*-style
black hole in Blender using only `bpy`: nested refractive
Geometry-Nodes shells (gravitational-lensing fake), a black
event-horizon occluder, and a volumetric emission+absorption
accretion disk — as reverse-engineered from Alaskan FX's
*"Create Realistic Black Holes in Blender"* tutorial.

Start with [`SKILL.md`](SKILL.md) — activation triggers,
requirements, quick-start commands, troubleshooting — then
[`references/`](references/) for the deep detail. The full
project (saved `.blend`, tests, CI, release) lives one directory
up in `../` (`projects/blender-black-hole-bpy/`).

Quick start:

```bash
blender -b --python scripts/build_blackhole.py -- --profile preview --render out.png
```
