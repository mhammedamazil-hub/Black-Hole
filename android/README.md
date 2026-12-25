# Gargantua Camera Android app

A Rust-backed Android/WebView camera editor for the Galaxy A9 class of Android tablet. The UI is local HTML/JavaScript; Rust validates the camera project and writes the JSON through JNI. The app does not include a replacement black-hole renderer.

## What the app does

- Plays the exact `blackhole.mp4` / `blackhole.webm` assets from the supplied zip.
- Edits Azimuth, Elevation, Distance, Field of view, Roll, and Frame centre X/Y.
- Adds/removes camera keyframes and edits an independent cubic-Bézier easing graph for every segment.
- Sets clip duration from 1–60 seconds and frame rate from 1–240 fps, including 24/30/60 fps shortcuts; duration changes scale keyframes proportionally.
- Uses raw Cycles encoding in Colab for timings other than the archive's fixed 5-second/24-fps finishing pass.
- Exports a shareable `gargantua-colab-package.zip` containing the validated camera JSON, the unchanged original zip, and the Colab wrapper/notebook.
- **Hold 1 frame** is the default preview: one source frame stays visible while camera settings are edited, and seeking selects a new still. **Play video** resumes continuous playback.
- The still uses an optional 2D framing guide. This is explicitly **not** a true 3D preview; azimuth/elevation are rendered by the original Blender pipeline in Colab.

## Build with GitHub Actions

Push changes to `arena/eb4a859c-black-hole` (or run the workflow manually). `.github/workflows/build-android-apk.yml` installs the Android NDK and Rust targets, tests the camera code, builds both Android ABIs, assembles the debug APK, and uploads:

- `gargantua-android-apk` — installable debug APK artifact.
- `gargantua-colab-package` — self-contained Colab handoff artifact.

The sandbox used for editing does not include Java, Rust, the Android SDK, or ADB, so the APK must be compiled by CI or a local Android toolchain.

## Local build prerequisites

Install JDK 17, Android SDK platform 35/build-tools 35.0.0, Android NDK 26.1.10909125, Rust stable, and `cargo-ndk`:

```bash
cargo install cargo-ndk --locked
rustup target add aarch64-linux-android armv7-linux-androideabi
export ANDROID_NDK_HOME=/path/to/android-sdk/ndk/26.1.10909125
export ANDROID_NDK_ROOT="$ANDROID_NDK_HOME"
```

From this directory:

```bash
cd rust
cargo test
cargo ndk --platform 26 -t arm64-v8a -t armeabi-v7a \
  -o ../app/src/main/jniLibs build --release
cd ..
./gradlew :app:assembleDebug
```

The resulting debug APK is `app/build/outputs/apk/debug/app-debug.apk`. Install it with ADB or Android Studio; no signing credentials are stored in the repository.

## Colab handoff

Open `../colab/Realone_Render.ipynb` in Google Colab, select a GPU runtime, run all cells, and upload the exported package. The wrapper imports the archive's own `animate.py`, `lighting.py`, and `rendering.py`; it does not edit those files. See `../colab/README.md` for render settings and the raw Cycles encoding option.
