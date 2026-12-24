"""Geometry construction: lens shells (Geometry Nodes), event horizon,
stand-in disk and the volumetric accretion-disk box.

Tutorial recipe (Alaskan FX): a cube subdivided 9x, Shift-Alt-S 'To Sphere',
Subdivision Surface x1 applied, To Sphere again -> 'Shell'.  A second
object ('Lens') carries a Geometry Nodes tree: Object Info(Shell) ->
Transform (scale 0.8) -> Geometry to Instance -> Duplicate Elements
(instance, amount = Integer) -> Scale Instances by
``1 + 4.25 * (Index/(count-1))**2.5`` -> Realize Instances ->
Set Shade Smooth -> Set Material.  The constants 0.8 / 4.25 / 2.5 / +1 are
narrated verbatim; the normalisation by ``count-1`` is the documented
reconstruction that makes their product land on the tutorial's halo
Map-Range interval (2.37..4, outer radius ~= 4.2).
"""
from __future__ import annotations

import bpy


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _link(tree, a, a_sock, b, b_sock):
    return tree.links.new(a.outputs[a_sock], b.inputs[b_sock])


def _gn_math(tree, operation, location, value2=None):
    node = None
    for type_name in ("FunctionNodeMath", "GeometryNodeMath",
                      "ShaderNodeMath"):
        try:
            node = tree.nodes.new(type_name)
            break
        except Exception:
            continue
    if node is None:
        raise RuntimeError("no Math node type available in Geometry Nodes")
    node.operation = operation
    node.location = location
    if value2 is not None:
        node.inputs[1].default_value = value2
    return node


def create_shell_source(name="Shell", radius=1.0, segments=32, rings=16,
                        subdivisions=1):
    """Unit sphere used as the GN instance source (hidden from render)."""
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=radius, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if subdivisions:
        mod = obj.modifiers.new("Subdiv", "SUBSURF")
        mod.levels = subdivisions
        mod.render_levels = subdivisions
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.hide_render = True  # tutorial hides the shell; GN still reads it
    return obj


def create_lens_object(shell_obj, material, shell_count=64,
                       base_scale=0.8, outer_multiplier=4.25, exponent=2.5,
                       name="Lens"):
    """Object whose Geometry Nodes tree builds the nested lens shells."""
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name

    group = bpy.data.node_groups.new("LensGeometry", "GeometryNodeTree")
    # interface: Geometry in -> Geometry out (Blender 4.x interface API,
    # with a fallback for the pre-4.0 inputs/outputs API)
    try:
        group.interface.new_socket(name="Geometry", in_out="INPUT",
                                   socket_type="NodeSocketGeometry")
        group.interface.new_socket(name="Geometry", in_out="OUTPUT",
                                   socket_type="NodeSocketGeometry")
    except Exception:
        group.inputs.new("NodeSocketGeometry", "Geometry")
        group.outputs.new("NodeSocketGeometry", "Geometry")

    gin = group.nodes.new("NodeGroupInput")
    gin.location = (-1200, 0)
    gout = None
    for type_name in ("GeometryNodeGroupOutput", "NodeGroupOutput"):
        try:
            gout = group.nodes.new(type_name)
            break
        except Exception:
            continue
    gout.location = (1200, 0)

    info = group.nodes.new("GeometryNodeObjectInfo")
    info.location = (-1000, 200)
    info.inputs["Object"].default_value = shell_obj

    transform = group.nodes.new("GeometryNodeTransform")
    transform.location = (-800, 200)
    transform.inputs["Scale"].default_value = (base_scale,) * 3
    _link(group, info, "Geometry", transform, "Geometry")

    to_instance = group.nodes.new("GeometryNodeGeometryToInstance")
    to_instance.location = (-600, 200)
    _link(group, transform, "Geometry", to_instance, "Geometry")

    duplicate = group.nodes.new("GeometryNodeDuplicateElements")
    duplicate.location = (-400, 200)
    duplicate.domain = "INSTANCE"
    duplicate.inputs["Amount"].default_value = int(shell_count)
    _link(group, to_instance, "Instances", duplicate, "Geometry")

    index = group.nodes.new("GeometryNodeInputIndex")
    index.location = (-400, -200)

    denom = max(1, int(shell_count) - 1)
    divide = _gn_math(group, "DIVIDE", (-200, -200), value2=float(denom))
    _link(group, index, "Index", divide, 0)
    power = _gn_math(group, "POWER", (-50, -200), value2=exponent)
    _link(group, divide, "Value", power, 0)
    multiply = _gn_math(group, "MULTIPLY", (100, -200),
                        value2=outer_multiplier)
    _link(group, power, "Value", multiply, 0)
    add = _gn_math(group, "ADD", (250, -200), value2=1.0)
    _link(group, multiply, "Value", add, 0)

    scale_instances = group.nodes.new("GeometryNodeScaleInstances")
    scale_instances.location = (150, 200)
    _link(group, duplicate, "Geometry", scale_instances, "Instances")
    _link(group, add, "Value", scale_instances, "Scale")

    realize = group.nodes.new("GeometryNodeRealizeInstances")
    realize.location = (400, 200)
    _link(group, scale_instances, "Instances", realize, "Geometry")

    try:
        smooth = group.nodes.new("GeometryNodeSetShadeSmooth")
        smooth.location = (600, 200)
        _link(group, realize, "Geometry", smooth, "Geometry")
        current_out, current_sock = smooth, "Geometry"
    except Exception:
        current_out, current_sock = realize, "Geometry"

    set_mat = group.nodes.new("GeometryNodeSetMaterial")
    set_mat.location = (800, 200)
    set_mat.inputs["Material"].default_value = material
    _link(group, current_out, current_sock, set_mat, "Geometry")
    _link(group, set_mat, "Geometry", gout, "Geometry")

    modifier = obj.modifiers.new("LensGeometryNodes", "NODES")
    modifier.node_group = group
    return obj, group


def create_event_horizon(radius=1.0, material=None, name="EventHorizon"):
    """Black sphere at the centre (tutorial: UV sphere scaled to ~0.1,
    emitted with strength 0; here radius 1.0 in scene units)."""
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=48, ring_count=24, radius=radius, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if material is not None:
        obj.data.materials.append(material)
    return obj


def create_standin_disk(radius=6.0, material=None, name="StandinDisk"):
    """Flat checker disk used in the tutorial to preview lensing."""
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=radius,
                                      fill_type="NGON", location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    if material is not None:
        obj.data.materials.append(material)
    obj.hide_render = True
    return obj


def create_accretion_volume_box(material, half_extent=18.0, thickness=2.0,
                                name="AccretionDisk"):
    """Flat box whose *volume* is the accretion disk (tutorial: cube
    scaled x60 on X/Y in edit mode, half-extent 60).  We use half-extent
    18 instead: every mask in the shader is exactly zero beyond
    radius 13, so a 120-wide box only makes Cycles march empty volume.
    Scale is applied to the mesh so Object texture coordinates are in
    world units as in the tutorial.
    """
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (half_extent, half_extent, thickness / 2.0)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material is not None:
        obj.data.materials.append(material)
    return obj
