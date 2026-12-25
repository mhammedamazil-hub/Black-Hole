"""Render the moving Cycles source plate, then use regular Python for the finish.

    blender -b --factory-startup --python animate.py -- --out frames --frames 1-120
    python finish.py --plate frames --out gargantua.mp4

Frames that already exist are skipped, so an interrupted render can simply be restarted.
To use the included plate without running Blender, just run python finish.py.
"""
import argparse
import math
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_blackhole   # noqa: E402
import lighting          # noqa: E402
import materials         # noqa: E402
import rendering         # noqa: E402

# The look: wider arcs, whiter front band, darker haze.
LOOK = {
    "disk": {
        "outer": 16.0,
        "emission_falloff": [(0.0, 0.0), (0.035, 0.10), (0.09, 0.62), (0.17, 1.0), (0.38, 0.82),
                             (0.64, 0.44), (0.85, 0.13), (1.0, 0.0)],
        "front_white": 0.82, "front_color": (1.0, 0.86, 0.74, 1.0), "front_gain": 1.4,
    },
    "haze": 0.055,
    "haze_value": 0.85,
}
CAMERA = {"elevation": 3.0, "azimuth": 0.0, "roll": 11.7, "center": (0.228, 0.008)}
WIDTH_START, WIDTH_END = 12.55, 12.2   # very slow push in
SPIN_DEGREES = 30.0                     # disk rotation over the whole clip


def setup(args, resolution):
    parts = build_blackhole.build(disk=LOOK["disk"], camera={**CAMERA, "frame_width": WIDTH_START})
    rendering.configure_cycles(64, args.samples, args.threshold, resolution,
                               step_rate=args.step_rate, device=args.device)
    rendering.configure_color()
    rendering.configure_compositor(resolution[0], haze=LOOK["haze"], haze_value=LOOK["haze_value"])
    scene = bpy.context.scene
    scene.render.use_persistent_data = True
    scene.cycles.use_animated_seed = False    # avoid random changes to the sampling pattern
    scene.render.image_settings.color_depth = "8"
    failed = [c for c in rendering.validate_scene(64) if not c[1]]
    print("VALIDATION", "OK" if not failed else "FAILED %s" % failed)
    if failed:
        sys.exit(1)
    return parts


def main():
    p = argparse.ArgumentParser(prog="animate.py")
    p.add_argument("--out", default="frames")
    p.add_argument("--frames", default="1-120", help="e.g. 1-120 or 1,60,120")
    p.add_argument("--total", type=int, default=120, help="clip length in frames (24 fps)")
    p.add_argument("--res", default="640x360")
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--threshold", type=float, default=0.1)
    p.add_argument("--step-rate", type=float, default=0.6)
    p.add_argument("--device", default="AUTO")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    resolution = tuple(int(v) for v in args.res.split("x"))
    parts = setup(args, resolution)
    cam, standin = parts["camera"], parts["standin"]
    if "-" in args.frames:
        a, b = map(int, args.frames.split("-"))
        frames = range(a, b + 1)
    else:
        frames = [int(v) for v in args.frames.split(",")]
    os.makedirs(args.out, exist_ok=True)
    for frame in frames:
        path = os.path.abspath(os.path.join(args.out, "f_%04d.png" % frame))
        if os.path.exists(path):
            continue
        t = (frame - 1) / max(args.total - 1, 1)
        # the disk copies the stand-in's rotation through its constraint
        standin.rotation_euler.z = math.radians(SPIN_DEGREES * t)
        width = WIDTH_START + (WIDTH_END - WIDTH_START) * t
        fresh = lighting.setup_camera(frame_width=width, **CAMERA)
        cam.matrix_world, cam.data = fresh.matrix_world.copy(), fresh.data
        bpy.data.objects.remove(fresh)
        bpy.context.scene.camera = cam
        bpy.context.view_layer.update()
        start = time.time()
        rendering.render_still(path)
        print("FRAME %d done in %.1fs" % (frame, time.time() - start), flush=True)


if __name__ == "__main__":
    main()
