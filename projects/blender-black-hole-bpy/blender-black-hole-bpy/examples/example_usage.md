# Example usage

From the skill directory (`blender-black-hole-bpy/scripts/`), or
equivalently via the project wrapper / absolute paths.

## Build the canonical tutorial project (64 shells, 1080p, 128 spp)

```bash
blender -b --python build_blackhole.py -- \
  --profile final --blend ../../project/blackhole.blend
```

## Render it (GPU machine)

```bash
blender -b --python build_blackhole.py -- \
  --profile final --device GPU \
  --blend ../../project/blackhole.blend \
  --render ../../project/renders/blackhole-final.png
```

## Fast CPU preview (what CI / a laptop should use first)

```bash
python build_blackhole.py --profile preview \
  --blend /tmp/bh.blend --render /tmp/bh.png
# 854x480, 16 shells, 16 samples — about a minute on 2 CPU cores
```

## Smoke test exactly like CI

```bash
python build_blackhole.py --profile test --blend /tmp/bh.blend --render /tmp/bh.png
python validate.py --blend /tmp/bh.blend --min-shells 8
```

## Custom look (overrides compose with profiles)

```bash
python build_blackhole.py --profile final \
  --resolution 1280x720 --shells 32 --samples 32 \
  --blend /tmp/bh32.blend --render /tmp/bh32.png
```

## Animated spiral (frames 1–100)

```bash
blender -b --python build_blackhole.py -- --profile preview \
  --animate-spiral --blend /tmp/bh_anim.blend
# then render the animation range from the saved .blend in Blender
```

## Without the compositor (raw Cycles output, for grading in an NLE)

```bash
python build_blackhole.py --profile preview --no-compositor --render /tmp/raw.png
```

## Python API (inside your own script)

```python
import sys, os
sys.path.insert(0, "blender-black-hole-bpy/scripts")  # <-- skill dir
import build_blackhole, rendering

cfg = build_blackhole.Config(profile="preview", samples=24)
objs = build_blackhole.build_scene(cfg)
build_blackhole.save_blend("project/blackhole.blend")
rendering.render_still(objs["scene"], "project/renders/blackhole.png")
```
