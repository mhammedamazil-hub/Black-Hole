"""Build the black-hole scene with Blender's Python API (``bpy``).

Run it any of these ways::

    blender -b --python build_blackhole.py -- --profile final
    python build_blackhole.py --profile preview --render out.png
    python -m ... (pip ``bpy`` wheel installed)

Profiles:
    test     320x180,   8 shells,   8 samples   (CI smoke test)
    preview  854x480,  64 shells,  16 samples   (fast visual check)
    final    1920x1080, 64 shells, 128 samples (tutorial HD; GPU rec.)

Defaults implement the tutorial *as filmed* (v3), reconstructed from
the actual video frames (320x180/854x480 10 s-interval frames obtained
via .github/workflows/fetch-tutorial-frames.yml; see
references/tutorial-frame-reconstruction.md).  Every narrated or
on-screen value is kept verbatim (64 shells, (i/4.25)^2.5+1 GN chain,
IOR chain constants, 128/128 bounces, 300 mm, step 0.1/max 64, Glare
Mix -0.77, blur 50/750).  Values the video never states numerically
(lens object scale, IOR tail gain, camera framing, emission gold,
absorption density, noise scales/dimensions, thickness) are calibrated
against the tutorial's own raw render frame (32:20) and marked as such
in the reconstruction notes.  The v2 Gumroad-calibrated look remains
available via Config overrides and is documented in
references/visual-difference-analysis.md.

The scene is always saved to a ``.blend`` file; add ``--render`` to also
render a PNG.  This module is the entry point of the
``blender-black-hole-bpy`` Agent Skill; see ../SKILL.md.
"""
from __future__ import annotations

import argparse
import os
import sys

# Make sibling modules importable whether we are launched by the Blender
# binary (``blender -b --python``), by a plain ``python`` with the pip
# ``bpy`` wheel, or imported from the project wrapper / tests.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import bpy
except ImportError as exc:  # pragma: no cover - exercised by humans only
    raise SystemExit(
        "bpy is not available. Install Blender >= 4.2 LTS, or the pip "
        "wheel:  pip install bpy==4.2.23  (see requirements.txt). "
        f"Original error: {exc}"
    )

import geometry  # noqa: E402
import lighting  # noqa: E402
import materials  # noqa: E402
import rendering  # noqa: E402

PROFILES = {
    "test": dict(resolution_x=320, resolution_y=180, shell_count=8,
                 samples=8),
    "preview": dict(resolution_x=854, resolution_y=480, shell_count=64,
                    samples=16),
    "final": dict(resolution_x=1920, resolution_y=1080, shell_count=64,
                  samples=128),
}

DISK_CFG = dict(
    # v3 tutorial-faithful disk (see tutorial-frame-reconstruction.md).
    # Exact/narrated: emission x25 chain, step/max-steps (rendering.py),
    # Float-Curve donut shape (points read at f0115), thickness bell,
    # spiral sqrt-MapRange FromMax 5.44 (f0153).  Calibrated against the
    # tutorial raw render (f0195): radii, thicknesses, gold colour,
    # absorption density/colour, noise scales/dimensions, spiral amount.
    emission_inner_radius=2.3,
    emission_outer_radius=10.5,
    absorption_outer_radius=13.0,
    emission_thickness=0.12,
    absorption_thickness=0.08,
    emission_strength=3.2,           # calibrated (tutorial chain x25
    absorption_strength=38.0,        #   with its contrast^pow mask)

    absorption_color=(0.10, 0.045, 0.015, 1.0),  # dark brown
    emission_color=(1.0, 0.68, 0.36, 1.0),       # deep gold (calibrated)
    radial_curve=[(0.0, 0.0), (0.189, 1.0), (0.4, 0.35), (0.6, 0.22),
                  (0.8, 0.1), (1.0, 0.0)],  # tail shallowed vs f0115 guess
    absorption_curve=[(0.0, 0.0), (0.12, 0.8), (0.38, 1.0), (0.7, 0.4),
                      (1.0, 0.0)],
    emission_large_scale=3.0,
    emission_small_scale=40.0,
    emission_large_detail=2.0,
    emission_small_detail=5.0,
    emission_large_dimension=0.15,
    emission_small_dimension=0.4,
    emission_noise_contrast=1.9,
    emission_noise_floor=0.04,
    absorption_large_scale=2.0,
    absorption_small_scale=20.0,
    absorption_large_detail=2.0,
    absorption_small_detail=4.0,
    absorption_large_dimension=0.2,
    absorption_small_dimension=0.3,
    absorption_noise_contrast=1.6,
    absorption_noise_floor=0.03,
    emission_rotation_offset=0.0,
    absorption_rotation_offset=1.7,
    spiral_amount=7.0,
    noise_mode="cartesian",          # tutorial mode (v2 polar = experiment)
    thickness_noise=True,            # Musgrave Z-wobble (tutorial)
    thickness_noise_scale=3.0,
    thickness_noise_detail=4.0,
    thickness_map_from_min=0.2,
    thickness_map_from_max=4.0,
    thickness_map_to_min=0.4,
    thickness_map_to_max=1.6,
)

class Config:
    def __init__(self, profile="preview", **overrides):
        values = dict(PROFILES[profile])
        values.update(overrides)
        values.setdefault("profile", profile)
        values.setdefault("disk", dict(DISK_CFG))
        values.setdefault("focal_mm", 300.0)       # tutorial exact
        # v3 framing calibrated against the tutorial raw render (f0195):
        # silhouette ~73% of frame height, centre x~0.70W, disk ~+13deg.
        values.setdefault("camera_distance", 98.0)
        values.setdefault("camera_elevation_deg", 6.5)
        values.setdefault("camera_roll_deg", -18.0)
        values.setdefault("camera_shift_x", -0.25)
        values.setdefault("camera_shift_y", 0.03)
        # tutorial-literal IOR chain (materials.make_lens_material);
        # ior_gain is the one calibration knob for its garbled tail.
        values.setdefault("lens_ior_gain", 3.8)  # calibrated (see doc)
        values.setdefault("lens_tail_mode", "parallel")
        values.setdefault("lens_facing_invert", False)
        # halo Refraction-Color amplification per shell crossing; the
        # tutorial panel value 2.0 compounds over ~16 inner-shell
        # crossings (x2^16) and blows the halo core out - calibrated.
        values.setdefault("lens_halo_to_min", 1.08)  # per-crossing gain
        values.setdefault("lens_roughness", 0.03)
        values.setdefault("lens_ior_subtract", 1.4)
        values.setdefault("lens_ior_power", -0.5)
        values.setdefault("event_horizon_radius", 0.1)  # tutorial: ~0.1 sphere
        # tutorial scales the Lens object down "a bit" (value unstated);
        # calibrated so the silhouette sits just inside the disk donut
        # inner edge (2.3) with the halo ring at L~2.37..4 object units.
        values.setdefault("lens_scale", 0.0164)  # calibrated capture r=2.3
        # Geometry Position returns evaluated object-space coords for GN
        # geometry on 4.2 (verified by landing tests), so the faithful
        # length_scale is 1.0; only override for experiments.
        values.setdefault("lens_length_scale", 1.0)
        values.setdefault("lens_outer_multiplier", 4.25)  # GN scale-chain divide
        values.setdefault("bounce_multiplier", 2)  # tutorial: 128 = 2x64
        values.setdefault("device", "CPU")          # CI-safe; tutorial used GPU
        values.setdefault("no_compositor", False)
        for key, val in values.items():
            setattr(self, key, val)

    def to_dict(self):
        return {k: v for k, v in vars(self).items()}


def build_scene(cfg: Config):
    """Build (but do not save/render) the full scene. Returns a dict."""
    geometry.clear_scene()
    scene = bpy.context.scene
    scene.name = "BlackHole"

    lens_material = materials.make_lens_material(
        shell_count=cfg.shell_count,
        ior_gain=cfg.lens_ior_gain, tail_mode=cfg.lens_tail_mode,
        roughness=cfg.lens_roughness, facing_invert=cfg.lens_facing_invert,
        halo_to_min=cfg.lens_halo_to_min,
        ior_subtract=cfg.lens_ior_subtract, ior_power=cfg.lens_ior_power,
        length_scale=(cfg.lens_length_scale if cfg.lens_length_scale
                      else 1.0 / cfg.lens_scale))
    horizon_material = materials.make_event_horizon_material()
    standin_material = materials.make_standin_disk_material()
    disk_material, disk_groups = materials.make_accretion_material(cfg.disk)

    shell = geometry.create_shell_source()
    lens, lens_group = geometry.create_lens_object(
        shell, lens_material, shell_count=cfg.shell_count,
        outer_multiplier=cfg.lens_outer_multiplier)
    lens.scale = (cfg.lens_scale,) * 3  # tutorial: scale Lens down a bit
    horizon = geometry.create_event_horizon(
        radius=cfg.event_horizon_radius, material=horizon_material)
    # tutorial: the r=0.1 black occluder stays visible (it blocks rays
    # that would otherwise leak through the centre).  Only hide it if a
    # caller asks for a vestigial sub-0.1 occluder (v2 experiment).
    if cfg.event_horizon_radius < 0.1:
        horizon.hide_render = True
    standin = geometry.create_standin_disk(radius=8.0,
                                           material=standin_material)
    disk = geometry.create_accretion_volume_box(disk_material)

    # tutorial: copy-rotation constraint from the (hidden) stand-in disk
    constraint = disk.constraints.new(type="COPY_ROTATION")
    constraint.target = standin

    lighting.setup_world_black()  # tutorial: absolute black world
    camera = lighting.setup_camera(
        focal_mm=cfg.focal_mm, distance=cfg.camera_distance,
        elevation_deg=cfg.camera_elevation_deg,
        roll_deg=cfg.camera_roll_deg,
        shift_x=cfg.camera_shift_x, shift_y=cfg.camera_shift_y,
        clip_start=0.01, clip_end=1000.0)  # tutorial panel values

    rendering.setup_render(
        scene, device=cfg.device, samples=cfg.samples,
        resolution_x=cfg.resolution_x, resolution_y=cfg.resolution_y,
        shell_count=cfg.shell_count,
        bounce_multiplier=cfg.bounce_multiplier)

    scale = cfg.resolution_y / 1080.0
    comp_ok = False if cfg.no_compositor else rendering.setup_compositor(
        scene,
        blur_small_px=max(2, int(50 * scale)),
        blur_large_px=max(4, int(750 * scale)))

    return {
        "scene": scene, "camera": camera, "lens": lens,
        "lens_group": lens_group, "shell": shell, "event_horizon": horizon,
        "standin_disk": standin, "accretion_disk": disk,
        "lens_material": lens_material, "disk_material": disk_material,
        "disk_groups": disk_groups, "compositor": comp_ok,
    }


def save_blend(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
    return path


def animate_spiral(objects, frames=100):
    """Optional spin: keyframe the Spiraling rotation offsets (driver-free)."""
    scene = objects["scene"]
    for node in objects["disk_groups"]["spiraling_nodes"]:
        socket = node.inputs["Rotation Offset"]
        scene.frame_set(1)
        socket.default_value = 0.0
        socket.keyframe_insert("default_value", frame=1)
        scene.frame_set(frames)
        socket.default_value = 3.14159
        socket.keyframe_insert("default_value", frame=frames)
    scene.frame_set(1)
    scene.frame_end = frames


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=sorted(PROFILES),
                        default="preview")
    parser.add_argument("--blend", default="project/blackhole.blend",
                        help="output .blend path ('' to skip saving)")
    parser.add_argument("--render", metavar="PNG", default=None,
                        help="also render this PNG path")
    parser.add_argument("--shells", type=int, default=None)
    parser.add_argument("--samples", type=int, default=None)
    parser.add_argument("--resolution", default=None,
                        help="WIDTHxHEIGHT, e.g. 1280x720")
    parser.add_argument("--device", choices=("CPU", "GPU"), default=None)
    parser.add_argument("--animate-spiral", action="store_true")
    parser.add_argument("--no-compositor", action="store_true")
    args = parser.parse_args(argv)

    overrides = {}
    if args.shells:
        overrides["shell_count"] = args.shells
    if args.samples:
        overrides["samples"] = args.samples
    if args.resolution:
        w, h = args.resolution.lower().split("x")
        overrides["resolution_x"], overrides["resolution_y"] = int(w), int(h)
    if args.device:
        overrides["device"] = args.device
    if args.no_compositor:
        overrides["no_compositor"] = True

    cfg = Config(profile=args.profile, **overrides)
    objects = build_scene(cfg)
    scene = objects["scene"]

    if args.animate_spiral:
        animate_spiral(objects)

    if args.blend:
        save_blend(args.blend)
        print(f"[build] saved {args.blend}")
    if args.render:
        rendering.render_still(scene, args.render)
        print(f"[build] rendered {args.render}")
    print(f"[build] Blender {bpy.app.version_string} profile={args.profile} "
          f"shells={cfg.shell_count} samples={cfg.samples} "
          f"{cfg.resolution_x}x{cfg.resolution_y} "
          f"compositor={'on' if objects['compositor'] else 'off'}")
    return objects


if __name__ == "__main__":
    # ``blender -b --python script.py -- args`` passes Blender's own
    # arguments too; only the part after ``--`` belongs to us.
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = argv[1:]
    main(argv)
