"""Build the black-hole scene from nothing with bpy and save it as a .blend.

    blender -b --factory-startup --python build_blackhole.py -- --out blackhole.blend
    blender -b --factory-startup --python build_blackhole.py -- --render test.png --res 960x540 --samples 16
"""
import argparse
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
for folder in (HERE, os.path.join(HERE, "scripts")):
    if os.path.exists(os.path.join(folder, "geometry.py")) and folder not in sys.path:
        sys.path.insert(0, folder)

import geometry    # noqa: E402
import lighting    # noqa: E402
import materials   # noqa: E402
import rendering   # noqa: E402

LENS_SCALE = 0.4   # "scale this down a bit to make the scale more workable" (0.4 calibrated)
SCHWARZSCHILD_RS = 2.0  # lens units, before LENS_SCALE; same apparent shadow as the tutorial lens


def build(lens_model="tutorial", shells=64, stage="full", domain="cylinder", stars=0.0, halo=True,
          disk=None, camera=None, lens_scale=LENS_SCALE, ramp_white=materials.RAMP_WHITE,
          radial_normals=True, half_height=0.5):
    """Create every object, material, the world and the camera. Returns a dict of objects."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    parts = bpy.data.collections.new("Black Hole")
    scene.collection.children.link(parts)

    disk = dict(disk or {})
    if lens_model != "tutorial":
        disk.setdefault("inner", 2.1)   # ISCO (3 rs) in the lens' isotropic coordinates
    cfg = {**materials.DISK, **disk}
    shell = geometry.make_shell(parts)
    lens_mat = materials.lens_material(lens_model, shells, ramp_white, halo, radial_normals)
    lens = geometry.make_lens(shell, lens_mat, parts, count=shells, rs=SCHWARZSCHILD_RS)
    # A geodesic that crosses the photon sphere must not slip past the horizon sphere.
    radius = geometry.HORIZON_RADIUS if lens_model == "tutorial" else 0.99
    horizon = geometry.make_horizon(materials.horizon_material(), parts, radius)
    standin = geometry.make_standin_disk(materials.standin_material(), parts, cfg["inner"], cfg["outer"])
    lens.scale = (lens_scale,) * 3
    horizon.scale = tuple(s * lens_scale for s in horizon.scale)
    volume = geometry.make_disk_domain(materials.disk_material(**disk), standin, parts, domain,
                                       radius=cfg["outer"] * 1.16, half_height=half_height)
    standin.hide_render = stage != "lens"
    volume.hide_render = stage != "full"
    standin.hide_set(stage != "lens")

    lighting.setup_world(stars=stars, ring_glow=lighting.RING_GLOW if lens_model == "tutorial" else 0.0)
    cam = lighting.setup_camera(collection=parts, **(camera or {}))
    return {"shell": shell, "lens": lens, "horizon": horizon, "standin": standin, "disk": volume, "camera": cam}


def parse(argv):
    p = argparse.ArgumentParser(prog="build_blackhole.py")
    p.add_argument("--out", help="save the scene to this .blend")
    p.add_argument("--render", help="also render a still to this PNG")
    p.add_argument("--res", default="1920x1080")
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--threshold", type=float, default=0.1, help="adaptive noise threshold")
    p.add_argument("--lens", choices=("tutorial", "geodesic", "schwarzschild"), default="tutorial")
    p.add_argument("--stage", choices=("lens", "sky", "full"), default="full",
                   help="lens = checker stand-in disk, sky = no disk (use with --stars)")
    p.add_argument("--shells", type=int, default=64)
    p.add_argument("--domain", choices=("cylinder", "cube"), default="cylinder")
    p.add_argument("--stars", type=float, default=0.0)
    p.add_argument("--elevation", type=float, default=3.0)
    p.add_argument("--azimuth", type=float, default=0.0)
    p.add_argument("--roll", type=float, default=11.7)
    p.add_argument("--frame-width", type=float, default=11.7)
    p.add_argument("--center", type=float, nargs=2, default=(0.228, -0.0065))
    p.add_argument("--no-compositor", action="store_true")
    p.add_argument("--device", default="AUTO")
    p.add_argument("--step-rate", type=float, default=0.25)
    p.add_argument("--haze", type=float, default=0.105)
    p.add_argument("--disk", default="{}", help="JSON overrides for materials.DISK")
    return p.parse_args(argv)


def main():
    args = parse(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    resolution = tuple(int(v) for v in args.res.lower().split("x"))
    build(args.lens, args.shells, args.stage, args.domain, args.stars, disk=json.loads(args.disk), camera={
        "frame_width": args.frame_width, "elevation": args.elevation, "azimuth": args.azimuth,
        "roll": args.roll, "center": tuple(args.center)})
    rendering.configure_cycles(args.shells, args.samples, args.threshold, resolution,
                               step_rate=args.step_rate, device=args.device)
    rendering.configure_color()
    if args.stage == "full" and not args.no_compositor:
        rendering.configure_compositor(resolution[0], haze=args.haze)
    failed = [c for c in rendering.validate_scene(args.shells) if not c[1]]
    print("VALIDATION", "OK" if not failed else "FAILED %s" % failed)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.out), compress=True)
        print("SAVED", os.path.abspath(args.out), os.path.getsize(args.out))
    if args.render:
        print("RENDERED %.1fs %s" % rendering.render_still(args.render))
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
