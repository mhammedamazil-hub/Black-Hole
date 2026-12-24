"""Scene-construction tests (run with pip ``bpy`` + pytest, or inside
Blender: ``blender -b --python tests/test_scene.py``).

No rendering happens here: we build the *test* profile in memory and
assert the tutorial's load-bearing structures exist and are wired up.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "blender-black-hole-bpy", "scripts"))

import bpy  # noqa: E402
import build_blackhole  # noqa: E402


def _build():
    cfg = build_blackhole.Config(profile="test")
    return build_blackhole.build_scene(cfg), cfg


def test_expected_objects_exist():
    objs, _cfg = _build()
    scene = bpy.context.scene
    names = {o.name for o in scene.objects}
    for expected in ("Lens", "Shell", "EventHorizon", "AccretionDisk",
                     "StandinDisk", "Camera"):
        assert expected in names, f"missing object {expected}"
    assert objs["lens"] is not None


def test_lens_geometry_nodes_and_bounces():
    _objs, cfg = _build()
    scene = bpy.context.scene
    lens = bpy.data.objects["Lens"]
    mods = [m for m in lens.modifiers if m.type == "NODES"]
    assert mods, "Lens needs a Geometry Nodes modifier"
    types = {n.bl_idname for n in mods[0].node_group.nodes}
    for needed in ("GeometryNodeGeometryToInstance",
                   "GeometryNodeDuplicateElements",
                   "GeometryNodeScaleInstances",
                   "GeometryNodeRealizeInstances",
                   "GeometryNodeSetMaterial"):
        assert needed in types, f"GN node {needed} missing"
    # tutorial panel: Total/Transmission = 2 x shells (128 @64),
    # Diffuse/Glossy 4, Volume 0
    assert scene.cycles.transmission_bounces == 2 * cfg.shell_count
    assert scene.cycles.max_bounces == 2 * cfg.shell_count
    assert scene.cycles.diffuse_bounces == 4
    assert scene.cycles.glossy_bounces == 4
    assert scene.cycles.volume_bounces == 0


def test_materials_and_groups():
    _build()
    lens_mat = bpy.data.materials["LensMaterial"]
    lens_types = {n.bl_idname for n in lens_mat.node_tree.nodes}
    assert "ShaderNodeBsdfRefraction" in lens_types

    disk_mat = bpy.data.materials["AccretionDiskMaterial"]
    disk_types = {n.bl_idname for n in disk_mat.node_tree.nodes}
    for needed in ("ShaderNodeEmission", "ShaderNodeVolumeAbsorption",
                   "ShaderNodeAddShader", "ShaderNodeFloatCurve",
                   "ShaderNodeGroup"):
        assert needed in disk_types, f"disk node {needed} missing"
    # volume output must be connected
    out = [n for n in disk_mat.node_tree.nodes
           if n.bl_idname == "ShaderNodeOutputMaterial"][0]
    assert any(l.to_node == out and l.to_socket.name == "Volume"
               for l in disk_mat.node_tree.links)

    for group in ("SphericalCoordinates", "CartesianCoordinates",
                  "Spiraling", "Thickness"):
        assert bpy.data.node_groups.get(group) is not None, group


def test_camera_world_and_render_settings():
    _build()
    scene = bpy.context.scene
    assert scene.camera is not None
    assert abs(scene.camera.data.lens - 300.0) < 1.0  # tutorial: 300mm
    assert scene.render.engine == "CYCLES"
    assert scene.cycles.device == "CPU"
    assert abs(scene.cycles.volume_step_rate - 0.1) < 1e-6
    assert scene.cycles.volume_max_steps == 64
    assert scene.world is not None
    # no light objects (tutorial deletes the default light)
    assert not [o for o in scene.objects if o.type == "LIGHT"]


def test_blend_roundtrip(tmp_path=None):
    import tempfile
    _build()
    path = os.path.join(tempfile.mkdtemp(), "roundtrip.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert os.path.getsize(path) > 10_000
    bpy.ops.wm.open_mainfile(filepath=path)
    assert bpy.data.objects.get("Lens") is not None


if __name__ == "__main__":
    test_expected_objects_exist()
    test_lens_geometry_nodes_and_bounces()
    test_materials_and_groups()
    test_camera_world_and_render_settings()
    test_blend_roundtrip()
    print("test_scene: ALL PASSED")
