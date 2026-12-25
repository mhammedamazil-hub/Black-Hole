# Black-Hole

**Gargantua Studio** — a single-file HTML studio that renders your own black hole videos, entirely on your own machine.

## Run it

Open `index.html` in a current Chrome, Edge or Firefox (double-click works — no build, no server, no internet needed), or serve the folder:

```bash
python3 -m http.server 8000
```

## What you can do

- **Camera tab** — orbit, distance, zoom, roll, and *Frame centre X/Y* to place the black hole anywhere in frame (or drag / shift-drag / scroll in the viewport). Auto-key writes camera keyframes on the timeline.
- **Easing graphs** — pick a preset (Linear, Ease in, Ease out, Ease-in-out, Snap out, Overshoot) or draw your own curve in the graph editor (click to add points, drag to shape, right-click to remove). The curve controls how the camera travels between keyframes — and it's baked into the exported video.
- **Look tab** — arc spread, band whiteness, blue haze, lens strength, disk thickness, dust, brightness, photon ring, glow, exposure, rotation, stars.
- **Preview** runs at minimum quality (180p, 34 ray steps) so it stays instant; **release any slider** and a full-quality frame flashes on top, then fades — so you see exactly what changed.
- **Render tab** — pick resolution (up to 1080p), fps, duration and quality, press **Render video**. Your GPU draws every frame (WebGL2 geodesic ray-marcher, encoded with WebCodecs/VP9 where available) and the WebM downloads automatically — also listed under **Clips**.

Everything is local: no uploads, no server, no dependencies.

## /realone camera editor

`realone/` is published at `/realone/` on GitHub Pages. It uses the WebGL black-hole
renderer with the full **Camera** controls (azimuth, elevation, distance, field of
view, roll, and frame centre), keyframes, and a separate easing graph for each
segment between keys. The **Look** panel is removed; Render and Export remain.

The live preview stays at minimum quality, while releasing a camera control shows
one full-quality frame. Disk rotation uses the zip's fixed source timing: 30° over
its original 5-second, 24 fps clip (6° per second), with no additional rotation control.

## Instagram reel (Remotion, rendered by GitHub Actions)

`reel/` contains a Remotion project that renders a **20 s, 1080×1920 Instagram Reel**
of the black hole with expressive multi-font captions (Archivo Black / Bebas Neue /
Permanent Marker / Inter) and camera choreography driven by the same easing graphs
as the studio app.

Every push to this branch that touches `reel/**` triggers `.github/workflows/render-reel.yml`:

1. **stills job** — typecheck + one preview still per caption scene, committed back to
   `reel/preview/` so frames can be inspected over git;
2. **full job** — renders the MP4 (Remotion + WebGL geodesic ray-marcher, `--gl=swangle`),
   verifies it with ffprobe, commits probe frames back, and publishes it as the
   **`instagram-reel` release asset** (see the repo's Releases page).

## Skill files

`skill/gargantua-blackhole/` contains the Blender/Cycles version of the same black hole (bpy scripts, references and the original Cycles plate) — see `skill/gargantua-blackhole/SKILL.md`.
