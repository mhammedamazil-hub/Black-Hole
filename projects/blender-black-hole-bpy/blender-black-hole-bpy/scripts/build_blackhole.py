"""Build the black-hole scene with Blender's Python API (``bpy``).

Run it any of these ways::

    blender -b --python build_blackhole.py -- --profile final
    python build_blackhole.py --profile preview --render out.png
    python -m ... (pip ``bpy`` wheel installed)

Profiles:
    test     320x180,  8 shells,  8 samples   (CI smoke test)
    preview  854x480, 16 shells, 16 samples   (fast visual check)
    final    1920x1080, 32 shells, 128 samples (v2 look; GPU recommended)

Defaults implement the v2 tuned look validated against Alaskan FX's own
Gumroad renders of the tutorial project file (see
references/visual-difference-analysis.md).  Where the tutorial narrates
an exact value it is kept (300 mm lens, shell radius curve, volume
step/max steps, IOR chain shape); camera distance/elevation/roll/shift,
world, disk radial curve and noise scales are v2 tuning.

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
    "preview": dict(resolution_x=854, resolution_y=480, shell_count=16,
                    samples=16),
    "final": dict(resolution_x=1920, resolution_y=1080, shell_count=32,
                  samples=128),
}

DISK_CFG = dict(
    # v2 tuned disk (see visual-difference-analysis.md): rim spike +
    # dark lane + fast falloff matching the reference band mapping.
    emission_inner_radius=2.3,
    emission_outer_radius=11.0,
    absorption_outer_radius=13.0,
    emission_thickness=0.15,
    absorption_thickness=0.10,
    emission_strength=6.0,
    absorption_strength=6.0,
    absorption_color=(0.12, 0.04, 0.008, 1.0),  # dark brown
    emission_large_scale=4.0,
    emission_small_scale=25.0,
    emission_noise_contrast=2.4,
    emission_noise_floor=0.03,
    absorption_large_scale=2.4,
    absorption_small_scale=12.0,
    absorption_noise_contrast=2.2,
    absorption_noise_floor=0.03,
    emission_rotation_offset=0.0,
    absorption_rotation_offset=1.7,
    spiral_amount=4.5,
    radial_curve=[(0.0, 0.0), (0.015, 0.65), (0.05, 0.10), (0.16, 0.55),
                  (0.30, 0.5), (0.55, 0.12), (1.0, 0.0)],
    noise_mode="polar",
    polar_radius_scale=0.6,
    polar_phi_scale=0.22,
    polar_theta_scale=3.0,
)

class Config:
    def __init__(self, profile="preview", **overrides):
        values = dict(PROFILES[profile])
        values.update(overrides)
        values.setdefault("profile", profile)
        values.setdefault("disk", dict(DISK_CFG))
        values.setdefault("focal_mm", 300.0)       # tutorial exact
        values.setdefault("camera_distance", 85.0)  # v2 framing (Gumroad hero)
        values.setdefault("camera_elevation_deg", 6.0)  # v2: front-band openness
        values.setdefault("camera_roll_deg", -6.0)  # v2: disk diagonal
        values.setdefault("camera_shift_x", -0.20)  # v2: silhouette right of centre
        values.setdefault("camera_shift_y", 0.0)
        values.setdefault("lens_ior_coefficient", 0.055)  # v2 tuned (see analysis)
        values.setdefault("lens_facing_min", 0.55)
        values.setdefault("lens_halo_to_max", 1.1)
        values.setdefault("lens_ior_bend_offset", 0.55)
        values.setdefault("lens_ior_subtract", 1.4)
        values.setdefault("lens_ior_power", -0.5)
        values.setdefault("event_horizon_radius", 0.05)  # v2: tutorial shrinks occluder
        values.setdefault("lens_scale", 0.68)  # tutorial scales the Lens down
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
        ior_coefficient=cfg.lens_ior_coefficient,
        facing_min=cfg.lens_facing_min,
        halo_to_max=cfg.lens_halo_to_max,
        ior_bend_offset=cfg.lens_ior_bend_offset,
        ior_subtract=cfg.lens_ior_subtract, ior_power=cfg.lens_ior_power,
        length_scale=1.0 / cfg.lens_scale)
    horizon_material = materials.make_event_horizon_material()
    standin_material = materials.make_standin_disk_material()
    disk_material, disk_groups = materials.make_accretion_material(cfg.disk)

    shell = geometry.create_shell_source()
    lens, lens_group = geometry.create_lens_object(
        shell, lens_material, shell_count=cfg.shell_count)
    lens.scale = (cfg.lens_scale,) * 3  # tutorial: scale Lens down a bit
    horizon = geometry.create_event_horizon(
        radius=cfg.event_horizon_radius, material=horizon_material)
    if cfg.event_horizon_radius < 0.1:
        # v2: the occluder is vestigial (silhouette comes from rays
        # landing in the disk hole); visible at r=0.05 the lens
        # magnifies it into a spurious black disc at frame centre.
        horizon.hide_render = True
    standin = geometry.create_standin_disk(material=standin_material)
    disk = geometry.create_accretion_volume_box(disk_material)

    # tutorial: copy-rotation constraint from the (hidden) stand-in disk
    constraint = disk.constraints.new(type="COPY_ROTATION")
    constraint.target = standin

    lighting.setup_world_navy()
    camera = lighting.setup_camera(
        focal_mm=cfg.focal_mm, distance=cfg.camera_distance,
        elevation_deg=cfg.camera_elevation_deg,
        roll_deg=cfg.camera_roll_deg,
        shift_x=cfg.camera_shift_x, shift_y=cfg.camera_shift_y)

    rendering.setup_render(
        scene, device=cfg.device, samples=cfg.samples,
        resolution_x=cfg.resolution_x, resolution_y=cfg.resolution_y,
        shell_count=cfg.shell_count)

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
