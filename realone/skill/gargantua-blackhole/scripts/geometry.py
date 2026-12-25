"""Geometry for the bpy black hole: shell mesh, nested-shell lens (Geometry Nodes),
event horizon, checker stand-in disk and the volumetric accretion-disk domain.

Everything is created through bpy / bmesh data APIs, so it runs in `blender -b`.
"""
import math

import bmesh
import bpy
import numpy as np

# Values stated in the tutorial's narration (see references/video-walkthrough.md)
SHELL_COUNT = 64        # "Integer" node
SHELL_SPREAD = 4.25     # count / 4.25
SHELL_EXPONENT = 2.5    # (index / (count / 4.25)) ** 2.5 + 1
SHELL_SCALE = 0.8       # Transform Geometry scale
SHELL_CUTS = 9          # Subdivide > 9 cuts
HORIZON_RADIUS = 0.5    # UV sphere "shrunk down to something like 0.5"


def link(obj, collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def _to_sphere(mesh):
    """Same result as Mesh > Transform > To Sphere (factor 1): mean radius for all verts."""
    co = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    dist = np.linalg.norm(co, axis=1)
    radius = float(dist.mean())
    mesh.vertices.foreach_set("co", (co / dist[:, None] * radius).ravel())
    mesh.update()
    return radius


def make_shell(collection=None, cuts=SHELL_CUTS, subsurf=1):
    """Cube -> Subdivide(9) -> To Sphere -> Subsurf(1, applied) -> To Sphere -> shade smooth."""
    mesh = bpy.data.meshes.new("shell")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    bm.to_mesh(mesh)
    bm.free()
    _to_sphere(mesh)
    obj = link(bpy.data.objects.new("shell", mesh), collection)
    if subsurf:
        mod = obj.modifiers.new("Subdivision", "SUBSURF")
        mod.levels = mod.render_levels = subsurf
        depsgraph = bpy.context.evaluated_depsgraph_get()
        baked = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
        obj.modifiers.clear()
        obj.data = baked
        bpy.data.meshes.remove(mesh)
        mesh = baked
        mesh.name = "shell"
    radius = _to_sphere(mesh)
    mesh.shade_smooth()
    obj["bh_base_radius"] = radius
    obj.hide_render = True
    obj.hide_viewport = False
    obj.hide_set(True)
    return obj


def shell_radii(base_radius, count=SHELL_COUNT, spread=SHELL_SPREAD,
                exponent=SHELL_EXPONENT, scale=SHELL_SCALE):
    """Radii produced by the node tree, innermost first (used by tests and validation)."""
    return [base_radius * scale * ((i / (count / spread)) ** exponent + 1.0) for i in range(count)]


def _math(nodes, op, a=None, b=None, label="", loc=(0, 0)):
    node = nodes.new("ShaderNodeMath")
    node.operation = op
    node.label = label
    node.location = loc
    for index, value in ((0, a), (1, b)):
        if isinstance(value, (int, float)):
            node.inputs[index].default_value = value
        elif value is not None:
            node.id_data.links.new(value, node.inputs[index])
    return node


def _isotropic_index(tree, radius_socket, rs_socket, loc):
    """N(rho) = (1 + rs/4rho)^3 / (1 - rs/4rho): Schwarzschild metric as an optical medium."""
    n, x, y = tree.nodes, *loc
    four = _math(n, "MULTIPLY", radius_socket, 4.0, "4 rho", (x, y))
    q = _math(n, "DIVIDE", rs_socket, four.outputs[0], "rs / 4 rho", (x + 170, y))
    q = _math(n, "MINIMUM", q.outputs[0], 0.95, "stay outside horizon", (x + 340, y))
    top = _math(n, "POWER", _math(n, "ADD", q.outputs[0], 1.0, "", (x + 510, y)).outputs[0], 3.0, "", (x + 680, y))
    bottom = _math(n, "SUBTRACT", 1.0, q.outputs[0], "", (x + 510, y - 170))
    return _math(n, "DIVIDE", top.outputs[0], bottom.outputs[0], "N(rho)", (x + 850, y))


def make_lens_tree(shell, material, count, spread, exponent, scale, rs):
    """Geometry Nodes: shell -> 64 scaled duplicates -> realized -> smooth -> material.

    Also stores `bh_ior`, the relative IOR each shell needs to follow a Schwarzschild
    geodesic. The tutorial shader ignores it; lens_model="schwarzschild" reads it.
    """
    tree = bpy.data.node_groups.new("BH Nested Shells", "GeometryNodeTree")
    tree.is_modifier = True
    face = tree.interface
    face.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for name, kind, value in (("Shell Count", "NodeSocketInt", count),
                              ("Spread", "NodeSocketFloat", spread),
                              ("Falloff Exponent", "NodeSocketFloat", exponent),
                              ("Shell Scale", "NodeSocketFloat", scale),
                              ("Schwarzschild Radius", "NodeSocketFloat", rs)):
        face.new_socket(name, in_out="INPUT", socket_type=kind).default_value = value
    face.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n, l = tree.nodes, tree.links
    gin, gout = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    gin.location, gout.location = (-1500, 0), (1500, 0)

    info = n.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = shell
    info.location = (-1300, 250)
    transform = n.new("GeometryNodeTransform")
    transform.location = (-1100, 250)
    to_instance = n.new("GeometryNodeGeometryToInstance")
    to_instance.location = (-900, 250)
    dup = n.new("GeometryNodeDuplicateElements")
    dup.domain = "INSTANCE"
    dup.location = (-700, 250)
    scale_inst = n.new("GeometryNodeScaleInstances")
    scale_inst.location = (300, 250)
    store = n.new("GeometryNodeStoreNamedAttribute")
    store.data_type, store.domain = "FLOAT", "INSTANCE"
    store.inputs["Name"].default_value = "bh_ior"
    store.location = (520, 250)
    realize = n.new("GeometryNodeRealizeInstances")
    realize.location = (740, 250)
    smooth = n.new("GeometryNodeSetShadeSmooth")
    smooth.location = (940, 250)
    setmat = n.new("GeometryNodeSetMaterial")
    setmat.inputs["Material"].default_value = material
    setmat.location = (1140, 250)

    l.new(info.outputs["Geometry"], transform.inputs["Geometry"])
    l.new(gin.outputs["Shell Scale"], transform.inputs["Scale"])
    l.new(transform.outputs[0], to_instance.inputs[0])
    l.new(to_instance.outputs[0], dup.inputs["Geometry"])
    l.new(gin.outputs["Shell Count"], dup.inputs["Amount"])

    step = _math(n, "DIVIDE", gin.outputs["Shell Count"], gin.outputs["Spread"], "count / 4.25", (-700, -50))

    def factor(offset, y):
        index = _math(n, "ADD", dup.outputs["Duplicate Index"], offset, "", (-500, y))
        index = _math(n, "MAXIMUM", index.outputs[0], 0.0, "", (-330, y))
        ratio = _math(n, "DIVIDE", index.outputs[0], step.outputs[0], "", (-160, y))
        power = _math(n, "POWER", ratio.outputs[0], gin.outputs["Falloff Exponent"], "^ 2.5", (10, y))
        return _math(n, "ADD", power.outputs[0], 1.0, "+ 1", (180, y))

    here = factor(0.0, -50)
    l.new(dup.outputs["Geometry"], scale_inst.inputs["Instances"])
    l.new(here.outputs[0], scale_inst.inputs["Scale"])

    # Relative index between the media on either side of shell i, sampled at mid radii.
    base = _math(n, "MULTIPLY", gin.outputs["Shell Scale"], float(shell["bh_base_radius"]), "innermost radius", (-500, -900))
    inner = _math(n, "MULTIPLY", factor(-0.5, -400).outputs[0], base.outputs[0], "", (350, -400))
    outer = _math(n, "MULTIPLY", factor(0.5, -650).outputs[0], base.outputs[0], "", (350, -650))
    n_in = _isotropic_index(tree, inner.outputs[0], gin.outputs["Schwarzschild Radius"], (520, -400))
    n_out = _isotropic_index(tree, outer.outputs[0], gin.outputs["Schwarzschild Radius"], (520, -800))
    ior = _math(n, "DIVIDE", n_in.outputs[0], n_out.outputs[0], "relative IOR", (1540, -500))
    l.new(scale_inst.outputs[0], store.inputs["Geometry"])
    l.new(ior.outputs[0], store.inputs["Value"])

    l.new(store.outputs[0], realize.inputs[0])
    l.new(realize.outputs[0], smooth.inputs["Geometry"])
    l.new(smooth.outputs[0], setmat.inputs["Geometry"])
    l.new(setmat.outputs[0], gout.inputs[0])
    return tree


def make_lens(shell, material, collection=None, count=SHELL_COUNT, spread=SHELL_SPREAD,
              exponent=SHELL_EXPONENT, scale=SHELL_SCALE, rs=1.6):
    """Host cube whose Geometry Nodes modifier outputs the nested refraction shells."""
    mesh = bpy.data.meshes.new("Lens")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bm.to_mesh(mesh)
    bm.free()
    lens = link(bpy.data.objects.new("Lens", mesh), collection)
    mesh.materials.append(material)
    lens["bh_shells"] = count
    mod = lens.modifiers.new("Nested Shells", "NODES")
    mod.node_group = make_lens_tree(shell, material, count, spread, exponent, scale, rs)
    return lens


def make_horizon(material, collection=None, radius=HORIZON_RADIUS):
    mesh = bpy.data.meshes.new("Event Horizon")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    mesh.materials.append(material)
    obj = link(bpy.data.objects.new("Event Horizon", mesh), collection)
    obj.scale = (radius,) * 3
    return obj


def make_standin_disk(material, collection=None, inner=3.0, outer=10.0, segments=96):
    """Checkerboard annulus used to look at the lensing before the volumetric disk exists."""
    mesh = bpy.data.meshes.new("Disk Stand-in")
    verts, faces = [], []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        verts += [(inner * math.cos(a), inner * math.sin(a), 0), (outer * math.cos(a), outer * math.sin(a), 0)]
        j = (i + 1) % segments
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    return link(bpy.data.objects.new("Disk Stand-in", mesh), collection)


def make_disk_domain(material, standin, collection=None, shape="cylinder", radius=12.0, half_height=1.0):
    """Mesh that carries the volume shader.

    "cube" is the tutorial's cube scaled ~60x in X/Y. "cylinder" bounds the same shader
    tightly, so Cycles does not march through empty space (identical image, far faster).
    """
    mesh = bpy.data.meshes.new("Accretion Disk")
    bm = bmesh.new()
    if shape == "cube":
        bmesh.ops.create_cube(bm, size=2.0)
        bmesh.ops.scale(bm, vec=(60.0, 60.0, half_height), verts=bm.verts)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=radius, radius2=radius, depth=2 * half_height)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = link(bpy.data.objects.new("Accretion Disk", mesh), collection)
    con = obj.constraints.new("COPY_ROTATION")
    con.target = standin
    return obj
