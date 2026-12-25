---
name: gargantua-blackhole
description: Build a black hole in Blender Cycles and finish a 5 second, 24 fps film with FFmpeg. Use for accretion disk animation, thin lensed filaments, turbulent wisps, localized photon-ring glow, crossing shadows, camera matching and reusable reference-driven compositing. Includes the original moving Cycles plate for fast, local restyling.
license: MIT
compatibility: Python 3.11 with NumPy and OpenCV, FFmpeg with libx264 and ffprobe. Blender 4.2 LTS with Cycles only required to rebuild the source plate.
---

# Gargantua black hole: build, restyle, animate

## Reproduce the finished shot

The delivered movie has two stages. The original **640x360 Cycles animation** is included in
`plates/cycles.mp4`. A second, shot-specific pass renders new strands, smoke, light and shadows at
**1920x1080**. Do not stop after `animate.py` or just resize the input. That produces the old look.
The finishing pass needs neither the tutorial nor any stills. The reference is a visual target, not a layer.

Run these commands from the directory containing this file. Keep it intact when installing the skill.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
ffmpeg -version
ffprobe -version

# A quick still first; use --width 1920 to judge subpixel lines.
python scripts/finish.py --width 960 --still 1 --out check.png
# 120 frames. Silent progressive H.264, 24/1 fps, exactly 5.000 s.
python scripts/finish.py --out gargantua.mp4
```

On Windows use `.venv\Scripts\python.exe` instead of `python` and put the FFmpeg binaries on PATH.
The `.partial.mp4` is promoted to the requested path only after ffprobe decodes and checks the video.

### Choose the right control

Change one value at a time. The default for each multiplier is 1.0. A zero disables that contribution,
not the Cycles structure behind it. Stay close to 1 unless testing isolation.

| Marked feature | `finish.py` control | What to check at full resolution |
|---|---|---|
| Thin visible lines in the upper arc | `--strands 1.15` | Ivory threads separated by copper and dark gaps, not a white slab |
| Smoke on the left | `--smoke 1.1` | Wisps break away from the top of the tail; the very end fades into space |
| Small glow | `--glint 0.9` | The circle gets hot only as it meets the band, not all the way around |
| Little shadows on both sides | `--shadows 1.1` | Short dark lanes below the foreground, with lit fibers visible between them |
| Darker background | `--haze 0.85` | Blue-black in the center, near black in the distant sky |
| Flow speed | `--velocity 0.8` | Slows procedural advection, not the 24 fps time base or the source plate |

```bash
# Compare the same instant with and without the foreground absorption.
python scripts/finish.py --still 43 --shadows 0 --out clear.png
python scripts/finish.py --still 43 --out shadow.png
# Render one continuous camera move without the loop handoff.
python scripts/finish.py --no-loop --width 1280 --crf 16 --out push.mp4
```

The [finishing guide](references/finishing.md) covers registration, lighting, motion, retargeting,
and checks for common mistakes. This is an artistic optical approximation, not a physics simulation.

## When to use what

| Task | Do this |
|---|---|
| Export the animated final or an individual frame | `scripts/finish.py` |
| Modify the spatial profiles or turbulence | `scripts/detail.py` |
| Rebuild the base animation from scratch | `scripts/animate.py`, then `scripts/finish.py --plate frames` |
| One still, or lens debugging | `scripts/build_blackhole.py` |
| Change the look | edit `LOOK` / `CAMERA` at the top of `animate.py` |
| Understand the source tutorial | `references/video-walkthrough.md` |

## 1. Optional: rebuild the Cycles plate on Linux

```bash
curl -LO https://download.blender.org/release/Blender4.2/blender-4.2.23-linux-x64.tar.xz
tar xf blender-4.2.23-linux-x64.tar.xz
# headless Blender still needs these X11/GL libraries (Debian/Ubuntu)
sudo apt-get update && sudo apt-get install -y libxrender1 libxxf86vm1 libxfixes3 libxi6 \
  libxkbcommon0 libsm6 libice6 libgl1 libegl1 libgomp1 ffmpeg
export PATH="$PWD/blender-4.2.23-linux-x64:$PATH"
ldd blender-4.2.23-linux-x64/blender | grep "not found"    # must print nothing
```

## 2. Render the source plate

Run from `scripts/`.

```bash
# look check: two frames (about 1 min on 2 cores)
blender -b --factory-startup --python animate.py -- --out /tmp/test --frames 1,2

# full 5 s clip, 120 frames at 24 fps, detached so a shell timeout cannot kill it
setsid nohup blender -b --factory-startup --python animate.py -- --out /tmp/frames </dev/null >render.log 2>&1 &
grep -c FRAME render.log          # progress

# After all the frames have been written, either finish directly...
python finish.py --plate /tmp/frames --out finished.mp4
# ...or cache the base before finishing. Keep the supplied plate untouched.
ffmpeg -framerate 24 -start_number 1 -i /tmp/frames/f_%04d.png -frames:v 120 \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart base.mp4
python finish.py --plate base.mp4 --out finished-from-cache.mp4
```

Existing frames are skipped, so a stopped render resumes. **Use a fresh directory after a change to the
look**, or old and new frames get mixed. These are `animate.py` options, not `finish.py` options:

| Option | Default | Notes |
|---|---|---|
| `--res` | 640x360 | the source video's resolution; 1280x720 costs about 4x |
| `--samples` | 4 | denoised; raise to 16-32 on a GPU |
| `--step-rate` | 0.6 | volume step; 0.25 is finer and about 1.5x slower |
| `--frames` | 1-120 | range or list |
| `--total` | 120 | clip length used to time spin and push-in |

Measured on 2 CPU cores at 640x360: 8 samples / step 0.25 about 67 s per frame; 4 samples / step 0.6 about
30 s (with the wider disk), so 120 frames take about an hour. Time two frames before committing.

## 3. How the scene works

1. **Lens**: 64 nested Refraction shells made with Geometry Nodes; IOR rises towards the centre so rays curve.
2. **Horizon**: small zero-emission sphere swallows captured rays.
3. **Photon ring**: refraction colour ramps from 1 to 2 near the centre (the tutorial's "halo").
4. **Disk**: a volume with Emission + Absorption: donut mask x height mask x swirled multifractal noise.
5. **Camera**: 300 mm telephoto, 3 deg above the disk, rolled 11.7 deg.
6. **Post**: Filmic, streaks, 50 px glow, 750 px blur hue-shifted to blue (the haze).

The upper arc and lower ring are lensed light from the far half of the disk. The straight band in front is
the near half (world Y < 0, camera on -Y). That is why the two can be coloured separately.

## 4. Base art-direction controls

| Request | Change | Base plate value (original default) |
|---|---|---|
| "Arcs spread wider" | `disk.outer`; lift the tail of `disk.emission_falloff` | 16.0 (12.5), lifted |
| "Front band whiter" | `disk.front_white` 0..1, `disk.front_color` | 0.82, (1.0, 0.86, 0.74) (off) |
| Front band brighter | `disk.front_gain` | 1.4 (1.0) |
| "Haze darker" | `haze`, `haze_value` | 0.055, 0.85 (0.105, 1.0) |
| Framing | `WIDTH_START`, `WIDTH_END`, `CAMERA.center` | 12.55 -> 12.2, (0.228, 0.008) |
| Motion | `SPIN_DEGREES` | 30 over the clip |

Rules learned while tuning:

- Re-check the framing after changing `outer`. The close-up intentionally bleeds at the outer edges.
  Changing the camera requires re-registering the finishing pass, not just re-running it.
- Do the colour mix in **world** space (`Geometry > Position`). Object coordinates rotate with the disk, so
  the white patch would orbit the hole.
- `front_white` 0.85 with a cool colour looks grey-silver. Keep the white slightly warm.
- `front_gain` above about 1.5 bloats the band and hides the ring behind it.
- Emission colour is in linear light under Filmic: small channel changes read strongly.

## 5. Animation rules

- Rotate the **stand-in** disk; the volume follows through its Copy Rotation constraint.
- Keep `use_animated_seed = False` so noise does not boil between frames.
- `use_persistent_data = True` avoids rebuilding the 153k-vertex lens each frame.
- The lens is spherical and static, so disk rotation is safe; `seam_fix` hides the noise wrap seam.
- Rotation is rigid. Real disks rotate differentially; this does not simulate that, Doppler shift or spin.

## 6. Studying a tutorial video first

1. Install the watch skill: `git clone https://github.com/bradautomates/claude-video` and copy
   `skills/watch` to `~/.claude/skills/watch`. It needs both `ffmpeg` and `ffprobe` on PATH.
2. `python3 watch.py video.mp4 --engine local --detail balanced --no-whisper`. On long videos it warns that
   coverage is sparse (57 frames for 36 min here).
3. So also make contact sheets, and look at every one:
   `ffmpeg -i video.mp4 -vf "fps=1/8,drawtext=text='%{pts\:hms}':fontcolor=yellow,tile=3x3" s%02d.jpg`
4. Sample the showcase section at `fps=1` to learn the camera motion.
5. Pull full-size frames where numbers are on screen.
6. Transcribe with little RAM: split audio into 120 s chunks and run faster-whisper `tiny.en` on one thread.
   The whole-file run was killed for memory on 2 GB.

## 7. QA checklist

- `VALIDATION OK` in the log.
- Black/blue shadow, thin closed photon ring, arc above, ring below, band in front.
- The close-up crops the outermost lanes like the reference. The photon ring itself must fit.
- Compare a frame side by side with the reference: `ffmpeg -i ref.png -i mine.png -filter_complex hstack cmp.png`.
- `ffprobe` shows 120 frames, 24 fps, 5.000 s.
- Watch the clip for flicker, a rotating seam, or a sliding colour patch.

## 8. Troubleshooting

| Symptom | Fix |
|---|---|
| `libXrender.so.1: cannot open` | install the libraries in section 1 |
| Black disc where the lens is | bounces must be at least 2 x shells (128) |
| Combing at shell edges | keep the Layer Weight edge ramp |
| All shells have the same IOR | keep Realize Instances |
| Render dies with the shell | start it with `setsid nohup ... </dev/null &` |
| `pkill -f animate.py` kills your own shell | the pattern matches the command line running pkill; kill by PID |
| Flicker | fixed seed, denoise on, or more samples |
| Too slow | fewer samples, larger step rate, lower resolution, in that order |

More detail: [blender-workflow](references/blender-workflow.md), [shader nodes](references/shader-node-configurations.md),
[geometry](references/geometry-reference.md), [lighting and rendering](references/lighting-and-rendering.md),
[bpy notes](references/bpy-implementation-notes.md), [video walkthrough](references/video-walkthrough.md).
Timings in the older reference files come from the original 4-core machine.
