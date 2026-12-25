"""Render an Android camera project with the zip's original Blender modules.

Run inside Blender, for example:
  blender -b --factory-startup --python render_camera.py -- \
    --zip modify-black-hole-animation-effects.zip --project camera-project.json \
    --out frames --res 640x360 --samples 4 --device AUTO

This file is a wrapper, not a replacement renderer. It extracts the supplied
archive into a separate directory, imports its unmodified animate/lighting/
rendering modules, and calls their scene and Cycles functions for every frame.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
import zipfile

# Blender does not always put the script directory on sys.path.
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from camera_project import camera_to_zip, frame_count, load_project, sample_camera  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_extract(archive_path: Path, destination: Path) -> None:
    """Extract without allowing an archive path to escape destination."""
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    with zipfile.ZipFile(archive_path) as archive:
        for info in archive.infolist():
            target = (destination / info.filename).resolve()
            try:
                target.relative_to(root)
            except ValueError as error:
                raise ValueError(f"Unsafe path in source archive: {info.filename}") from error
        archive.extractall(destination)


def find_scripts(source_dir: Path) -> Path:
    candidates = sorted(source_dir.rglob("build_blackhole.py"))
    if len(candidates) != 1:
        raise FileNotFoundError(
            f"Expected one build_blackhole.py in the supplied zip, found {len(candidates)}"
        )
    return candidates[0].parent


def import_original_renderer(scripts_dir: Path):
    # Keep the archive's modules intact; only their normal Python import path
    # is changed so the wrapper can call them.
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import animate  # noqa: E402  (archive module)
    import lighting  # noqa: E402  (archive module)
    import rendering  # noqa: E402  (archive module)
    return animate, lighting, rendering


def parse_frames(specification: str, count: int) -> list[int]:
    if not specification:
        return list(range(1, count + 1))
    frames: list[int] = []
    for part in specification.split(","):
        part = part.strip()
        if "-" in part:
            first, last = (int(value) for value in part.split("-", 1))
            frames.extend(range(first, last + 1))
        elif part:
            frames.append(int(part))
    if not frames or any(frame < 1 or frame > count for frame in frames):
        raise ValueError(f"Frames must be between 1 and {count}")
    return frames


def parse_resolution(specification: str) -> tuple[int, int]:
    """Parse a Cycles resolution, rejecting dimensions FFmpeg cannot encode safely."""
    try:
        values = tuple(int(value) for value in specification.lower().split("x"))
    except ValueError as error:
        raise ValueError("Resolution must be WIDTHxHEIGHT") from error
    if len(values) != 2 or min(values) < 16 or any(value % 2 for value in values):
        raise ValueError("Resolution must be WIDTHxHEIGHT with even dimensions of at least 16")
    return values


def encode_frames(frames_dir: Path, output: Path, project: dict) -> None:
    """Encode raw Cycles PNGs and verify the requested timing in the MP4."""
    count = frame_count(project)
    missing = [frame for frame in range(1, count + 1) if not (frames_dir / f"f_{frame:04d}.png").exists()]
    if missing:
        raise FileNotFoundError(f"Cannot encode; missing {len(missing)} frames, first is {missing[0]}")
    output.parent.mkdir(parents=True, exist_ok=True)
    fps = project["fps"]
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", str(fps), "-start_number", "1",
        "-i", str(frames_dir / "f_%04d.png"), "-frames:v", str(count), "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ]
    subprocess.run(command, check=True)
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
        "-show_entries", "stream=nb_read_frames,avg_frame_rate,pix_fmt,duration",
        "-of", "json", str(output),
    ], text=True)
    streams = json.loads(probe).get("streams", [])
    if len(streams) != 1:
        raise RuntimeError(f"Could not inspect encoded video: {probe}")
    stream = streams[0]
    expected = {
        "nb_read_frames": str(count),
        "avg_frame_rate": f"{fps}/1",
        "pix_fmt": "yuv420p",
    }
    if any(stream.get(key) != value for key, value in expected.items()):
        raise RuntimeError(f"Unexpected encoded video settings: {stream}")
    expected_duration = count / fps
    try:
        actual_duration = float(stream["duration"])
    except (KeyError, TypeError, ValueError) as error:
        raise RuntimeError(f"Encoded video has no valid duration: {stream}") from error
    if abs(actual_duration - expected_duration) > max(0.001, 0.5 / fps):
        raise RuntimeError(
            f"Encoded duration {actual_duration:.6f}s does not match {expected_duration:.6f}s"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", required=True, type=Path, help="Original, unmodified zip archive")
    parser.add_argument("--project", required=True, type=Path, help="Android camera-project.json")
    parser.add_argument("--out", required=True, type=Path, help="Directory for f_0001.png etc.")
    parser.add_argument("--res", default="640x360")
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--threshold", type=float, default=0.1)
    parser.add_argument("--step-rate", type=float, default=0.6)
    parser.add_argument("--device", default="AUTO", help="AUTO, CPU, or GPU")
    parser.add_argument("--frames", default="", help="Optional frame list/range; default all project frames")
    parser.add_argument("--resume", action="store_true", help="Skip existing PNGs (use only for the same project)")
    parser.add_argument("--encode", type=Path, help="Also encode a raw Cycles MP4 after all frames exist")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    project = load_project(args.project)
    count = frame_count(project)
    resolution = parse_resolution(args.res)
    frames_dir = args.out.resolve()
    frames_dir.mkdir(parents=True, exist_ok=True)
    archive_hash = sha256(args.zip)
    # A hash-specific directory prevents an interrupted run from mixing source
    # extractions or silently reusing frames from a different camera project.
    source_dir = frames_dir.parent / f"source-{archive_hash[:12]}"
    safe_extract(args.zip, source_dir)
    scripts_dir = find_scripts(source_dir)
    animate, lighting, rendering = import_original_renderer(scripts_dir)

    import bpy  # noqa: E402  (only available inside Blender)

    setup_args = SimpleNamespace(
        samples=args.samples,
        threshold=args.threshold,
        step_rate=args.step_rate,
        device=args.device,
    )
    # This is the archive's own setup, including its original disk/material
    # values, compositor, Cycles bounces, and fixed disk rotation constraint.
    parts = animate.setup(setup_args, resolution)
    camera_object = parts["camera"]
    standin = parts["standin"]
    scene = bpy.context.scene
    scene.render.use_persistent_data = True
    scene.cycles.use_animated_seed = False
    scene.render.image_settings.color_depth = "8"

    requested_frames = parse_frames(args.frames, count)
    project_hash = sha256(args.project)
    manifest = {
        "format": "gargantua-camera-v1-render-manifest",
        "source_zip": args.zip.name,
        "source_zip_sha256": archive_hash,
        "camera_project_sha256": project_hash,
        "renderer_directory": str(scripts_dir),
        "renderer_python_sha256": {
            path.name: sha256(path) for path in sorted(scripts_dir.glob("*.py"))
        },
        "resolution": list(resolution),
        "samples": args.samples,
        "device_requested": args.device,
        "frame_count": count,
        "fps": project["fps"],
    }
    (frames_dir / "render-manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    for frame in requested_frames:
        path = frames_dir / f"f_{frame:04d}.png"
        if args.resume and path.exists():
            print(f"FRAME {frame} already exists; skipping", flush=True)
            continue
        # Match animate.py's normalized timing: first frame 0, last frame 1.
        normalized = (frame - 1) / max(count - 1, 1)
        camera = sample_camera(project, normalized * project["duration"])
        standin.rotation_euler.z = math.radians(animate.SPIN_DEGREES * normalized)
        fresh = lighting.setup_camera(**camera_to_zip(camera))
        camera_object.matrix_world = fresh.matrix_world.copy()
        camera_object.data = fresh.data
        bpy.data.objects.remove(fresh)
        scene.camera = camera_object
        bpy.context.view_layer.update()
        started = time.time()
        rendering.render_still(str(path))
        print(f"FRAME {frame} done in {time.time() - started:.1f}s", flush=True)

    if args.encode:
        encode_frames(frames_dir, args.encode.resolve(), project)
        print(f"ENCODED {args.encode.resolve()}", flush=True)
    print(f"RENDER COMPLETE: {frames_dir}", flush=True)


if __name__ == "__main__":
    main()
