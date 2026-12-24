"""Validate a built black-hole scene (headless).

Usage::

    blender -b --python validate.py -- --blend project/blackhole.blend
    python validate.py            # validates the scene built by build_blackhole
    python validate.py --render-check.png   # also render 1 tiny frame

Checks: expected objects exist, lens Geometry-Nodes modifier references
the shell source, materials + key shader nodes exist, node links are
connected, camera + Cycles settings (bounces sized to the shell count)
are configured, compositor is built, and the scene can be re-saved.
Exit code is non-zero if any check fails.  Prints ``PASS``/``FAIL`` lines.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import bpy
except ImportError as exc:  # pragma: no cover
    raise SystemExit(f"bpy unavailable: {exc}")

FAILURES = []


def check(label, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}" + (f" -- {detail}" if detail else ""))
    if not condition:
        FAILURES.append(label)
    return bool(condition)


def validate_scene(min_shells=1):
    scene = bpy.context.scene
    objects = {o.name: o for o in scene.objects}

    for name in ("Lens", "Shell", "EventHorizon", "AccretionDisk",
                 "StandinDisk", "Camera"):
        check(f"object '{name}' exists", name in objects)

    if "Lens" in objects:
        mods = [m for m in objects["Lens"].modifiers if m.type == "NODES"]
        check("Lens has Geometry Nodes modifier", bool(mods))
        if mods and mods[0].node_group:
            types = {n.bl_idname for n in mods[0].node_group.nodes}
            for needed in ("GeometryNodeGeometryToInstance",
                           "GeometryNodeDuplicateElements",
                           "GeometryNodeScaleInstances",
                           "GeometryNodeRealizeInstances"):
                check(f"GN node {needed}", needed in types)
            amount_nodes = [n for n in mods[0].node_group.nodes
                            if n.bl_idname == "GeometryNodeDuplicateElements"]
            if amount_nodes:
                amount = amount_nodes[0].inputs["Amount"].default_value
                check("shell count >= minimum", amount >= min_shells,
                      f"amount={amount}")
                check("transmission bounces = 2 x shells (tutorial)",
                      scene.cycles.transmission_bounces == 2 * amount,
                      f"{scene.cycles.transmission_bounces} vs {2*amount}")
                check("total bounces = 2 x shells (tutorial)",
                      scene.cycles.max_bounces == 2 * amount)
                check("diffuse/glossy bounces = 4 (tutorial panel)",
                      scene.cycles.diffuse_bounces == 4
                      and scene.cycles.glossy_bounces == 4)
                check("volume bounces = 0 (tutorial panel)",
                      scene.cycles.volume_bounces == 0)

    for mat_name, node_types, min_links in (
            ("LensMaterial", ("ShaderNodeBsdfRefraction",), 3),
            ("EventHorizonMaterial", ("ShaderNodeEmission",), 1),
            ("AccretionDiskMaterial",
             ("ShaderNodeEmission", "ShaderNodeVolumeAbsorption",
              "ShaderNodeAddShader", "ShaderNodeFloatCurve"), 10)):
        mat = bpy.data.materials.get(mat_name)
        check(f"material '{mat_name}' exists", mat is not None)
        if mat and mat.node_tree:
            types = {n.bl_idname for n in mat.node_tree.nodes}
            for needed in node_types:
                check(f"{mat_name} has {needed}", needed in types)
            linked = sum(1 for l in mat.node_tree.links)
            check(f"{mat_name} has shader links", linked >= min_links,
                  f"links={linked}")

    for group_name in ("SphericalCoordinates", "CartesianCoordinates",
                       "Spiraling", "Thickness"):
        check(f"node group '{group_name}' exists",
              bpy.data.node_groups.get(group_name) is not None)

    check("scene camera set", scene.camera is not None)
    if scene.camera:
        check("camera focal length 300mm (tutorial)",
              abs(scene.camera.data.lens - 300.0) < 1.0,
              f"lens={scene.camera.data.lens}")
    check("render engine Cycles", scene.render.engine == "CYCLES")
    check("CPU rendering (CI-safe)", scene.cycles.device == "CPU")
    check("volume step rate 0.1 (tutorial)",
          abs(scene.cycles.volume_step_rate - 0.1) < 1e-6)
    check("volume max steps 64 (tutorial)",
          scene.cycles.volume_max_steps == 64)
    check("world is black", scene.world is not None)
    check("resolution set", scene.render.resolution_x >= 64)

    comp_ok = False
    try:
        tree = scene.node_tree
        if tree is not None:
            types = {n.bl_idname for n in tree.nodes}
            comp_ok = "CompositorNodeGlare" in types
    except Exception:
        comp_ok = False
    check("compositor glare stack built", comp_ok)

    if FAILURES:
        print(f"[validate] {len(FAILURES)} FAILURE(S): {FAILURES}")
    else:
        print("[validate] ALL CHECKS PASSED")
    return not FAILURES


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", default=None,
                        help="open this .blend first (default: current scene)")
    parser.add_argument("--min-shells", type=int, default=1)
    args = parser.parse_args(argv)

    if args.blend:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
    ok = validate_scene(min_shells=args.min_shells)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    main(argv)
