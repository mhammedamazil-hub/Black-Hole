# Gargantua Android → Colab render handoff

## What is included

- `camera-project.json` — validated camera keyframes and one cubic-Bézier easing segment per interval.
- `modify-black-hole-animation-effects.zip` — the original archive, byte-for-byte unchanged.
- `render_camera.py` and `camera_project.py` — separate orchestration/validation code; no archived script is edited.
- `Realone_Render.ipynb` — Colab setup, upload, GPU render, finish, and download cells.

The Android app creates this package when **Export package** is pressed. The same package can be built from a checkout with:

```bash
python3 colab/package.py
```

The generated file is `out/gargantua-colab-package.zip` and is ignored by Git.

## Camera format

The editable camera channels are `azimuth`, `elevation`, `distance`, `field_of_view`, `roll`, and `center` (`Frame centre X/Y`). The default project reproduces the zip's 5-second, 24 fps camera push-in from frame width 12.55 to 12.2 with a 300 mm lens.

For each sampled camera, the wrapper converts Distance/FOV back to the zip's own parameters:

```text
focal_mm = 18 / tan(field_of_view / 2)
frame_width = distance * 36 / focal_mm
```

It then calls the archive's `lighting.setup_camera(...)` with those values. This preserves the archive's camera math rather than introducing a second 3D renderer.

## Clip timing

The Android editor accepts **1–60 seconds** and **1–240 fps**, including the 24, 30, and 60 fps shortcuts. Changing duration scales all keyframe times proportionally; changing FPS keeps their times unchanged. The project JSON carries `duration` and `fps`, and the wrapper renders `round(duration × fps)` frames.

The zip's `scripts/finish.py` is fixed to 120 frames at 24 fps for a 5-second clip and expects a 16:9 plate. The notebook therefore uses that original finishing pass only for **5 s / 24 fps with a 16:9 render**. Other timings or layouts automatically use the raw Cycles MP4 encoder. Its `ffprobe` check verifies the requested frame count, frame rate, pixel format, and duration without editing the archived script. The archive's rigid 30° disk rotation is applied over the rendered clip, as in `animate.py` when its total frame count is changed; there is no new rotation control.

## Render in Colab

1. Choose **Runtime → Change runtime type → GPU** (a free GPU tier when available).
2. Open `Realone_Render.ipynb` and run all cells.
3. Upload `gargantua-colab-package.zip` when the upload cell asks for it.
4. The notebook installs Blender 4.2.23 if needed, renders the frames, and downloads the MP4.

For a quick test, the wrapper also accepts `--frames 1,60,120` and `--resume`. A full render is required before encoding/finishing.

```bash
blender -b --factory-startup --python render_camera.py -- \
  --zip modify-black-hole-animation-effects.zip \
  --project camera-project.json --out frames \
  --res 640x360 --samples 4 --device AUTO
```

The default notebook uses the archive's original `scripts/finish.py` pass after the true 3D frames have been rendered when its timing and 16:9 layout requirements are met. Set `USE_ORIGINAL_FINISH = False` in the notebook to encode the Cycles frames directly instead. Raw encoding is also used automatically for other timings/layouts and checks the resulting MP4 with `ffprobe`. The original finishing pass is designed around the supplied plate; after a substantial reframing, inspect its registration before treating its output as the final art-directed result.

## Preview limitation

The Android WebView defaults to **Hold 1 frame**: one exact source frame remains visible while settings are edited, and seeking time-maps a new still for longer clips. **Play video** advances the camera timeline in real time while the 5-second source loops as a rough reference for longer clips. The still uses an optional 2D framing guide; it does **not** claim that this baked video provides true azimuth/elevation camera movement. The actual 3D camera render happens in Colab with the zip's Blender/Cycles pipeline.

The Android project is a debug APK workflow for the Galaxy A9 class of Android tablet. Build it from the repository's `build-android-apk` GitHub Actions workflow; the workflow uploads both the APK and the Colab package as artifacts.
