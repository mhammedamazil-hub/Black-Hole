# Gargantua local browser renderer

Open `renderer/index.html` in a current Chrome, Edge, or Firefox tab, or serve this repository and open `/renderer/`. There are no npm packages, build steps, uploads, Colab sessions, cloud GPUs, or other services required.

## Render in your own tab

1. Open the **Render** tab.
2. Choose a resolution and quality. The renderer uses your browser's WebGL2 implementation and local GPU/CPU.
3. In ordinary studio mode, choose a duration from **1–60 seconds** and either a 24/30/60-fps preset or a custom integer FPS from **1–240**.
4. Press **Render video**. WebCodecs produces WebM where supported; MediaRecorder is the fallback. The file downloads to your device and remains available under **Clips**.

## Render an Android camera project

1. Export `camera-project.json` from the Android editor.
2. In the local renderer's **Render** tab, choose **Import an exported camera-project.json** and select that file.
3. Scrub or play the timeline and press **Render video**.

The imported project is read-only: its duration, FPS, keyframe times, and one cubic-Bézier easing curve per segment are preserved. Look controls remain editable. **Clear import** restores the previous studio camera/timing state.

The browser shader uses its own Y-up/XZ coordinate system. The JSON adapter rotates azimuth, converts distance/FOV for the shader, negates roll, and maps frame-centre offsets into normalized screen coordinates. This is a real local WebGL2 ray-marched 3D render, but it is **not** a pixel-identical Blender/Cycles render. The original ZIP and the separate Blender/Cycles wrapper in `colab/` are unchanged; this local renderer does not require them.

## Files

- `index.html` — standalone UI, WebGL2 ray marcher, timeline, easing editor, and video exporter.
- `core.js` — dependency-free validation, interpolation, easing, and camera mapping.
- `core.test.cjs` — Node tests for timing, validation, per-segment easing, and mapping.

The protected repository-root `index.html` and `/realone/` are not modified by this renderer.
