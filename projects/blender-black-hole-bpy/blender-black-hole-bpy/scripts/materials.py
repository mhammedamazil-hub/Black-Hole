"""Shader construction for the Blender black-hole scene.

Faithful to the tutorial workflow (Alaskan FX, XWv1Ajc3tfU) in structure and
in every constant the narration states explicitly, with documented
adaptations where the narration is garbled or where Blender 4.x removed a
node (Musgrave).  See ``references/shader-reference.md`` for the mapping
table: tutorial operation -> node graph implemented here.
"""
from __future__ import annotations

import math

import bpy


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def _link(tree, from_node, from_socket, to_node, to_socket):
    return tree.links.new(
        from_node.outputs[from_socket], to_node.inputs[to_socket]
    )


def add_math(tree, operation, location, value2=None):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = operation
    node.location = location
    if value2 is not None:
        node.inputs[1].default_value = value2
    return node


def add_map_range(tree, location, from_min, from_max, to_min=0.0, to_max=1.0):
    node = tree.nodes.new("ShaderNodeMapRange")
    node.location = location
    node.data_type = "FLOAT"
    node.inputs["From Min"].default_value = from_min
    node.inputs["From Max"].default_value = from_max
    node.inputs["To Min"].default_value = to_min
    node.inputs["To Max"].default_value = to_max
    return node


def set_float_curve(node, points):
    """points: list of (x, y) replacing the default 2-point identity curve."""
    curve = node.mapping.curves[0]
    while len(curve.points) > len(points):
        curve.points.remove(curve.points[-1])
    while len(curve.points) < len(points):
        curve.points.new(1.0, 1.0)
    for point, (x, y) in zip(curve.points, points):
        point.location = (x, y)
        point.handle_type = "AUTO"


def add_noise_texture(tree, location, scale=5.0, detail=2.0, roughness=0.5,
                      dimension=1.0):
    """Musgrave (Blender <=3.x, tutorial) with Noise-texture fallback (>=4.0).

    Blender 4.0 removed ShaderNodeTexMusgrave and merged its fractal types
    into the Noise Texture node, so on current versions we get a Noise node
    with Detail/Roughness.  The graph wiring is identical either way.
    """
    try:
        node = tree.nodes.new("ShaderNodeTexMusgrave")
        node.musgrave_type = "MULTI_FRACTAL"
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        if "Dimension" in node.inputs:
            node.inputs["Dimension"].default_value = dimension
    except Exception:
        node = tree.nodes.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = roughness
    node.location = location
    return node


def _new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    return mat, tree, out


# --------------------------------------------------------------------------- #
# reusable node groups the tutorial links as downloads; rebuilt here from
# the maths the narration describes (radius / theta / phi).
# --------------------------------------------------------------------------- #
def _group(name, inputs, outputs):
    """inputs/outputs: list of (name, socket_type)."""
    group = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for sock_name, sock_type in inputs:
        group.interface.new_socket(
            name=sock_name, in_out="INPUT", socket_type=sock_type)
    for sock_name, sock_type in outputs:
        group.interface.new_socket(
            name=sock_name, in_out="OUTPUT", socket_type=sock_type)
    group_in = group.nodes.new("NodeGroupInput")
    group_in.location = (-900, 0)
    group_out = group.nodes.new("NodeGroupOutput")
    group_out.location = (900, 0)
    return group, group_in, group_out


def _set_group_default(group, name, value):
    """Set an interface socket default (the 4.x way; GroupInput sockets
    have no ``default_value`` of their own)."""
    for item in group.interface.items_tree:
        if item.name == name and getattr(item, "in_out", "INPUT") == "INPUT":
            item.default_value = value
            return


def build_spherical_coordinates_group():
    """Cartesian (X,Y,Z) -> Radius, Theta (polar angle from +Z), Phi (around Z)."""
    group, gin, gout = _group(
        "SphericalCoordinates",
        [("Vector", "NodeSocketVector")],
        [("Radius", "NodeSocketFloat"),
         ("Theta", "NodeSocketFloat"),
         ("Phi", "NodeSocketFloat")],
    )
    tree = group
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-600, 0)
    _link(tree, gin, "Vector", sep, "Vector")

    length = tree.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    length.location = (-600, -200)
    _link(tree, gin, "Vector", length, "Vector")
    _link(tree, length, "Value", gout, "Radius")

    # horizontal distance sqrt(x^2 + y^2)
    x2 = add_math(tree, "MULTIPLY", (-400, 200))
    _link(tree, sep, "X", x2, 0)
    _link(tree, sep, "X", x2, 1)
    y2 = add_math(tree, "MULTIPLY", (-400, 100))
    _link(tree, sep, "Y", y2, 0)
    _link(tree, sep, "Y", y2, 1)
    add = add_math(tree, "ADD", (-250, 150))
    _link(tree, x2, "Value", add, 0)
    _link(tree, y2, "Value", add, 1)
    sqrt = add_math(tree, "SQRT", (-100, 150))
    _link(tree, add, "Value", sqrt, 0)

    theta = add_math(tree, "ARCTAN2", (100, 150))
    _link(tree, sqrt, "Value", theta, 0)
    _link(tree, sep, "Z", theta, 1)
    _link(tree, theta, "Value", gout, "Theta")

    phi = add_math(tree, "ARCTAN2", (100, -100))
    _link(tree, sep, "Y", phi, 0)
    _link(tree, sep, "X", phi, 1)
    _link(tree, phi, "Value", gout, "Phi")
    return group


def build_cartesian_coordinates_group():
    """Radius, Theta, Phi -> Cartesian (X,Y,Z)."""
    group, gin, gout = _group(
        "CartesianCoordinates",
        [("Radius", "NodeSocketFloat"),
         ("Theta", "NodeSocketFloat"),
         ("Phi", "NodeSocketFloat")],
        [("Vector", "NodeSocketVector")],
    )
    tree = group
    sin_t = add_math(tree, "SINE", (-500, 200))
    _link(tree, gin, "Theta", sin_t, 0)
    horiz = add_math(tree, "MULTIPLY", (-300, 200))
    _link(tree, gin, "Radius", horiz, 0)
    _link(tree, sin_t, "Value", horiz, 1)

    cos_phi = add_math(tree, "COSINE", (-500, 0))
    _link(tree, gin, "Phi", cos_phi, 0)
    x = add_math(tree, "MULTIPLY", (-200, 0))
    _link(tree, horiz, "Value", x, 0)
    _link(tree, cos_phi, "Value", x, 1)

    sin_phi = add_math(tree, "SINE", (-500, -200))
    _link(tree, gin, "Phi", sin_phi, 0)
    y = add_math(tree, "MULTIPLY", (-200, -200))
    _link(tree, horiz, "Value", y, 0)
    _link(tree, sin_phi, "Value", y, 1)

    cos_t = add_math(tree, "COSINE", (-500, 400))
    _link(tree, gin, "Theta", cos_t, 0)
    z = add_math(tree, "MULTIPLY", (-200, 400))
    _link(tree, gin, "Radius", z, 0)
    _link(tree, cos_t, "Value", z, 1)

    comb = tree.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (200, 100)
    _link(tree, x, "Value", comb, "X")
    _link(tree, y, "Value", comb, "Y")
    _link(tree, z, "Value", comb, "Z")
    _link(tree, comb, "Vector", gout, "Vector")
    return group


def build_thickness_group():
    """One Value in -> symmetric Min/Max out (tutorial's 'Thickness' group).

    The tutorial groups a Value node, multiplies a copy by -1 into the
    Map Range 'From Max' and feeds the raw value to 'From Min', so a single
    exposed value controls the height mask of both disk layers.
    """
    group, gin, gout = _group(
        "Thickness",
        [("Value", "NodeSocketFloat")],
        [("Min", "NodeSocketFloat"), ("Max", "NodeSocketFloat")],
    )
    tree = group
    neg = add_math(tree, "MULTIPLY", (-300, 0), value2=-1.0)
    _link(tree, gin, "Value", neg, 0)
    _link(tree, neg, "Value", gout, "Min")
    _link(tree, gin, "Value", gout, "Max")
    _set_group_default(group, "Value", 0.35)
    return group


def build_spiraling_group(spherical, cartesian):
    """Warp a coordinate vector into spiralling accretion-disk coordinates.

    Tutorial recipe: flatten Z x2 (Vector Math Multiply) -> Spherical ->
    Theta ** Twist (-1.2) and Phi += Spiral * Radius**0.5 (mapped) +
    RotationOffset -> Cartesian.  The RotationOffset input is the handle
    used to randomise each noise texture and, optionally, to animate spin.
    """
    group, gin, gout = _group(
        "Spiraling",
        [("Vector", "NodeSocketVector"),
         ("Twist", "NodeSocketFloat"),
         ("Spiral", "NodeSocketFloat"),
         ("Rotation Offset", "NodeSocketFloat")],
        [("Vector", "NodeSocketVector")],
    )
    tree = group
    _set_group_default(group, "Twist", -1.2)
    _set_group_default(group, "Spiral", 1.0)
    _set_group_default(group, "Rotation Offset", 0.0)

    flat = tree.nodes.new("ShaderNodeVectorMath")
    flat.operation = "MULTIPLY"
    flat.location = (-750, 0)
    flat.inputs[1].default_value = (1.0, 1.0, 2.0)  # tutorial: Z x2 flatten
    _link(tree, gin, "Vector", flat, 0)

    sph = tree.nodes.new("ShaderNodeGroup")
    sph.node_tree = spherical
    sph.location = (-550, 100)
    _link(tree, flat, "Vector", sph, "Vector")

    # Theta ** Twist  (twist exponent, tutorial value -1.2)
    theta_pow = add_math(tree, "POWER", (-300, 250))
    _link(tree, sph, "Theta", theta_pow, 0)
    _link(tree, gin, "Twist", theta_pow, 1)

    # Phi += Spiral * map(Radius**0.5, 0..5 -> 0..spiral_range) + offset
    r_sqrt = add_math(tree, "POWER", (-300, -50), value2=0.5)
    _link(tree, sph, "Radius", r_sqrt, 0)
    r_map = add_map_range(tree, (-100, -50), 0.0, 5.0, 0.0, 1.0)
    _link(tree, r_sqrt, "Value", r_map, "Value")
    spiral_mul = add_math(tree, "MULTIPLY", (100, -50))
    _link(tree, r_map, "Result", spiral_mul, 0)
    _link(tree, gin, "Spiral", spiral_mul, 1)
    phi_add = add_math(tree, "ADD", (300, 0))
    _link(tree, sph, "Phi", phi_add, 0)
    _link(tree, spiral_mul, "Value", phi_add, 1)
    phi_off = add_math(tree, "ADD", (450, 0))
    _link(tree, phi_add, "Value", phi_off, 0)
    _link(tree, gin, "Rotation Offset", phi_off, 1)

    cart = tree.nodes.new("ShaderNodeGroup")
    cart.node_tree = cartesian
    cart.location = (650, 100)
    _link(tree, sph, "Radius", cart, "Radius")
    _link(tree, theta_pow, "Value", cart, "Theta")
    _link(tree, phi_off, "Value", cart, "Phi")
    _link(tree, cart, "Vector", gout, "Vector")
    return group


# --------------------------------------------------------------------------- #
# lens (gravitational-lensing shells)
# --------------------------------------------------------------------------- #
def make_lens_material(shell_count=64, halo_from_min=2.37, halo_from_max=4.0,
                       halo_to_max=1.35, ior_subtract=1.4, ior_power=-0.5,
                       ior_multiplier=2.8, ior_coefficient=None,
                       facing_min=0.55, ior_bend_offset=0.55, length_scale=1.0):
    """Refraction shells.

    Tutorial chain (constants as narrated): Object coords -> Vector Math
    Length -> subtract 1.4 -> power -0.5 -> divide by the shell count ->
    add 1, power 2, x2.8, then a second power 1.74 x22 ....  The garbled tail of that chain is rebuilt
    here into the equivalent clean form

        IOR = 1 + (2.8/7) * (max(L-1.4, 0.05)**-0.5 - 0.55)

    so IOR is large at the event horizon and tends to 1 at the outer
    shell, i.e. precisely the narrated intent ("bend more intensely
    toward the center").  The result is multiplied (on its excess over 1)
    by a LayerWeight facing ramp (blend 0.9) to remove the dark
    silhouette artefacts the tutorial fixes the same way.  A Map Range of
    the length (2.37..4) tints the Refraction colour up to ``halo_to_max``
    to create the bright photon-ring halo.
    """
    mat, tree, out = _new_material("LensMaterial")
    refraction = tree.nodes.new("ShaderNodeBsdfRefraction")
    refraction.location = (500, 100)
    refraction.inputs["Roughness"].default_value = 0.0
    _link(tree, refraction, "BSDF", out, "Surface")

    # Length source: Geometry Position (world), rescaled to the Lens
    # object's local units.  Texture Coordinate "Object" does NOT work
    # here: on Geometry-Nodes realised instances it returns the source
    # instance's local coordinates (~1 on every shell), which makes the
    # IOR gradient vanish (verified experimentally, v2 diag-ior-length).
    geom = tree.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1100, 200)
    scale_vec = tree.nodes.new("ShaderNodeVectorMath")
    scale_vec.operation = "SCALE"
    scale_vec.location = (-920, 200)
    scale_vec.inputs["Scale"].default_value = length_scale
    _link(tree, geom, "Position", scale_vec, 0)
    length = tree.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    length.location = (-700, 200)
    _link(tree, scale_vec, "Vector", length, 0)

    sub = add_math(tree, "SUBTRACT", (-500, 200), value2=ior_subtract)
    _link(tree, length, "Value", sub, 0)
    clamp = add_math(tree, "MAXIMUM", (-350, 200), value2=0.05)
    _link(tree, sub, "Value", clamp, 0)
    power = add_math(tree, "POWER", (-200, 200), value2=ior_power)
    _link(tree, clamp, "Value", power, 0)
    # Clean normalisation of the narrated chain (see module docstring):
    #   excess = (bend - 0.55) * (2.8/11)  ->  IOR 2.0 at the horizon,
    #   ~1.12 at the halo inner edge (L=2.37), ~1.01 at the outer shell.
    offset = add_math(tree, "SUBTRACT", (-50, 200), value2=ior_bend_offset)
    _link(tree, power, "Value", offset, 0)
    multiply = add_math(tree, "MULTIPLY", (100, 200),
                        value2=(ior_coefficient if ior_coefficient is not None
                                else ior_multiplier / 7.0))
    _link(tree, offset, "Value", multiply, 0)

    # facing ramp: kill the excess IOR at grazing silhouettes
    layer = tree.nodes.new("ShaderNodeLayerWeight")
    layer.location = (-200, -250)
    layer.inputs["Blend"].default_value = 0.9  # tutorial value
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (0, -250)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (facing_min,) * 3 + (1.0,)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    _link(tree, layer, "Facing", ramp, "Fac")
    facing_mul = add_math(tree, "MULTIPLY", (250, 200))
    _link(tree, multiply, "Value", facing_mul, 0)
    _link(tree, ramp, "Color", facing_mul, 1)

    add_one = add_math(tree, "ADD", (400, 200), value2=1.0)
    _link(tree, facing_mul, "Value", add_one, 0)
    _link(tree, add_one, "Value", refraction, "IOR")

    # photon-ring halo tint: length 2.37..4 (tutorial) -> colour 1..halo_to_max
    halo = add_map_range(tree, (100, -100), halo_from_min, halo_from_max,
                         1.0, halo_to_max)
    _link(tree, length, "Value", halo, "Value")
    combine = tree.nodes.new("ShaderNodeCombineXYZ")
    combine.location = (300, -100)
    _link(tree, halo, "Result", combine, "X")
    _link(tree, halo, "Result", combine, "Y")
    _link(tree, halo, "Result", combine, "Z")
    _link(tree, combine, "Vector", refraction, "Color")
    return mat


def make_event_horizon_material():
    """Black occluder sphere: Emission with strength 0 (tutorial)."""
    mat, tree, out = _new_material("EventHorizonMaterial")
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (300, 0)
    emission.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    emission.inputs["Strength"].default_value = 0.0
    _link(tree, emission, "Emission", out, "Surface")
    return mat


def make_standin_disk_material():
    """Flat checker emission disk used to preview lensing (tutorial)."""
    mat, tree, out = _new_material("StandinDiskMaterial")
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (500, 0)
    emission.inputs["Strength"].default_value = 1.0
    _link(tree, emission, "Emission", out, "Surface")
    coord = tree.nodes.new("ShaderNodeTexCoord")
    coord.location = (-700, 0)
    checker = tree.nodes.new("ShaderNodeTexChecker")
    checker.location = (-400, 0)
    checker.inputs["Scale"].default_value = 5.0
    _link(tree, coord, "Object", checker, "Vector")
    _link(tree, checker, "Color", emission, "Color")
    return mat


# --------------------------------------------------------------------------- #
# volumetric accretion disk
# --------------------------------------------------------------------------- #
def _disk_masks(tree, x, coord, thickness_group, thickness_value,
                radial_from_min, radial_from_max, radial_curve,
                noise_thickness_scale=1.0):
    """Radial donut mask x height mask, as narrated in the tutorial.

    Returns (mask_node, length_node, radial_mapped_node).
    """
    length = tree.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    length.location = (coord.location.x + 250, coord.location.y - 250)
    _link(tree, coord, "Object", length, 0)

    radial_map = add_map_range(
        tree, (length.location.x + 250, length.location.y),
        radial_from_min, radial_from_max)
    _link(tree, length, "Value", radial_map, "Value")
    curve = tree.nodes.new("ShaderNodeFloatCurve")
    curve.location = (radial_map.location.x + 250, radial_map.location.y)
    set_float_curve(curve, radial_curve)
    _link(tree, radial_map, "Result", curve, "Value")

    # height: |Z| (thickness-modulated) -> Map Range via Thickness group
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (coord.location.x + 250, coord.location.y - 500)
    _link(tree, coord, "Object", sep, "Vector")
    thick_node = tree.nodes.new("ShaderNodeGroup")
    thick_node.node_tree = thickness_group
    thick_node.location = (sep.location.x, sep.location.y - 250)
    thick_node.inputs["Value"].default_value = thickness_value
    height_map = tree.nodes.new("ShaderNodeMapRange")
    height_map.data_type = "FLOAT"
    height_map.location = (sep.location.x + 300, sep.location.y)
    _link(tree, thick_node, "Min", height_map, "From Min")
    _link(tree, thick_node, "Max", height_map, "From Max")
    # Tutorial: signed Z -> Map Range(-thickness..+thickness) -> bell
    # Float Curve.  The Thickness group supplies the symmetric range.
    height_map.inputs["To Min"].default_value = 0.0
    height_map.inputs["To Max"].default_value = 1.0
    if noise_thickness_scale != 1.0:
        z_mul = add_math(tree, "MULTIPLY", (sep.location.x + 225,
                                            sep.location.y),
                         value2=noise_thickness_scale)
        _link(tree, sep, "Z", z_mul, 0)
        _link(tree, z_mul, "Value", height_map, "Value")
    else:
        _link(tree, sep, "Z", height_map, "Value")
    height_curve = tree.nodes.new("ShaderNodeFloatCurve")
    height_curve.location = (height_map.location.x + 250, height_map.location.y)
    set_float_curve(height_curve, [(0.0, 0.0), (0.35, 0.85), (0.5, 1.0),
                                   (0.65, 0.85), (1.0, 0.0)])
    _link(tree, height_map, "Result", height_curve, "Value")

    mask = add_math(tree, "MULTIPLY", (curve.location.x + 300, 0))
    _link(tree, curve, "Value", mask, 0)
    _link(tree, height_curve, "Value", mask, 1)
    return mask, length, radial_map


def _noise_detail(tree, x, coord, spiraling_group, offset, z_compress,
                  large_scale, large_detail, small_scale, small_detail,
                  contrast, floor_add, spiral_amount=1.0,
                  spherical_group=None, noise_mode="cartesian",
                  polar_radius_scale=3.0, polar_phi_scale=0.35,
                  polar_theta_scale=6.0):
    """Large x small noise on spiralled coordinates (tutorial detail stack)."""
    spiral = tree.nodes.new("ShaderNodeGroup")
    spiral.node_tree = spiraling_group
    spiral.location = (x, -350)
    spiral.inputs["Rotation Offset"].default_value = offset
    if "Spiral" in spiral.inputs:
        spiral.inputs["Spiral"].default_value = spiral_amount
    _link(tree, coord, "Object", spiral, "Vector")

    vec = spiral
    if noise_mode == "polar" and spherical_group is not None:
        # Arc-streak sampling (v2 experiment E3): feed noise with
        # (radius*pr, phi*pp, (theta-pi/2)*pt).  Small pp stretches
        # features along the orbit into long arcs; pr keeps radial
        # banding thin.  Phi offset pi/2 puts the atan2 seam on the
        # far side (+Y), hidden behind the silhouette.
        sph = tree.nodes.new("ShaderNodeGroup")
        sph.node_tree = spherical_group
        sph.location = (x + 80, -180)
        _link(tree, vec, "Vector", sph, "Vector")
        r_mul = add_math(tree, "MULTIPLY", (x + 240, -120),
                         value2=polar_radius_scale)
        _link(tree, sph, "Radius", r_mul, 0)
        phi_off = add_math(tree, "ADD", (x + 240, -220),
                           value2=1.5708 + offset)
        _link(tree, sph, "Phi", phi_off, 0)
        phi_mul = add_math(tree, "MULTIPLY", (x + 380, -220),
                           value2=polar_phi_scale)
        _link(tree, phi_off, "Value", phi_mul, 0)
        th_c = add_math(tree, "SUBTRACT", (x + 240, -320), value2=1.5708)
        _link(tree, sph, "Theta", th_c, 0)
        th_mul = add_math(tree, "MULTIPLY", (x + 380, -320),
                          value2=polar_theta_scale * z_compress)
        _link(tree, th_c, "Value", th_mul, 0)
        comb = tree.nodes.new("ShaderNodeCombineXYZ")
        comb.location = (x + 500, -220)
        _link(tree, r_mul, "Value", comb, "X")
        _link(tree, phi_mul, "Value", comb, "Y")
        _link(tree, th_mul, "Value", comb, "Z")
        vec = comb
    elif z_compress != 1.0:
        # tutorial compresses the noise Z axis (x6 for the absorption stack)
        scaled = tree.nodes.new("ShaderNodeVectorMath")
        scaled.operation = "MULTIPLY"
        scaled.location = (x + 200, -350)
        scaled.inputs[1].default_value = (1.0, 1.0, z_compress)
        _link(tree, spiral, "Vector", scaled, 0)
        vec = scaled

    large = add_noise_texture(tree, (x + 450, -200), scale=large_scale,
                              detail=large_detail, roughness=0.65,
                              dimension=0.3)
    _link(tree, vec, "Vector", large, "Vector")
    small = add_noise_texture(tree, (x + 450, -500), scale=small_scale,
                              detail=small_detail, roughness=0.8,
                              dimension=0.15)
    _link(tree, vec, "Vector", small, "Vector")

    product = add_math(tree, "MULTIPLY", (x + 700, -350))
    _link(tree, large, "Fac", product, 0)
    _link(tree, small, "Fac", product, 1)
    power = add_math(tree, "POWER", (x + 850, -350), value2=contrast)
    _link(tree, product, "Value", power, 0)
    add = add_math(tree, "ADD", (x + 1000, -350), value2=floor_add)
    _link(tree, power, "Value", add, 0)
    # gain stage: the raw product of two noise Facs averages ~0.2; without
    # this the disk is almost everywhere at the floor value and the
    # detail contrast is invisible (documented tuning improvement)
    gain = add_math(tree, "MULTIPLY", (x + 1150, -350), value2=2.2)
    _link(tree, add, "Value", gain, 0)
    return gain


def make_accretion_material(cfg):
    """Volumetric disk: Emission volume + Absorption volume (tutorial).

    ``cfg`` keys (all documented in references/shader-reference.md):
    emission_strength, absorption_strength, absorption_color,
    emission_inner_radius, emission_outer_radius,
    absorption_outer_radius, emission_thickness, absorption_thickness,
    twist, spiral, noise offsets/scales...
    """
    spherical = build_spherical_coordinates_group()
    cartesian = build_cartesian_coordinates_group()
    thickness_group = build_thickness_group()
    spiraling = build_spiraling_group(spherical, cartesian)

    mat, tree, out = _new_material("AccretionDiskMaterial")
    coord = tree.nodes.new("ShaderNodeTexCoord")
    coord.location = (-1600, 300)

    radial_curve = cfg.get("radial_curve",
                           [(0.0, 0.0), (0.08, 0.55), (0.2, 1.0), (0.5, 0.45),
                            (0.85, 0.12), (1.0, 0.0)])
    em_mask, _length, radial_map = _disk_masks(
        tree, 0, coord, thickness_group,
        thickness_value=cfg.get("emission_thickness", 0.45),
        radial_from_min=cfg.get("emission_inner_radius", 1.6),
        radial_from_max=cfg.get("emission_outer_radius", 9.0),
        radial_curve=radial_curve)
    em_noise = _noise_detail(
        tree, -1100, coord, spiraling,
        offset=cfg.get("emission_rotation_offset", 0.0),
        z_compress=1.0,
        large_scale=cfg.get("emission_large_scale", 1.6),
        large_detail=2.0,
        small_scale=cfg.get("emission_small_scale", 9.0),
        small_detail=6.0,
        contrast=cfg.get("emission_noise_contrast", 2.0),
        floor_add=cfg.get("emission_noise_floor", 0.05),
        spiral_amount=cfg.get("spiral_amount", 2.2),
        spherical_group=spherical, noise_mode=cfg.get("noise_mode", "cartesian"),
        polar_radius_scale=cfg.get("polar_radius_scale", 3.0),
        polar_phi_scale=cfg.get("polar_phi_scale", 0.35),
        polar_theta_scale=cfg.get("polar_theta_scale", 6.0))

    em_value = add_math(tree, "MULTIPLY", (em_mask.location.x + 450, 200))
    _link(tree, em_mask, "Value", em_value, 0)
    _link(tree, em_noise, "Value", em_value, 1)
    em_strength = add_math(
        tree, "MULTIPLY", (em_value.location.x + 200, 200),
        value2=cfg.get("emission_strength", 25.0))  # tutorial: ~x25
    _link(tree, em_value, "Value", em_strength, 0)

    # emission colour: hot gold at the inner edge falling to deep red
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (em_strength.location.x, -100)
    elements = ramp.color_ramp.elements
    elements[0].position = 0.0
    elements[0].color = (1.0, 0.82, 0.5, 1.0)
    elements[1].position = 1.0
    elements[1].color = (0.55, 0.1, 0.015, 1.0)
    mid = elements.new(0.35)
    mid.color = (1.0, 0.42, 0.1, 1.0)
    _link(tree, radial_map, "Result", ramp, "Fac")

    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (700, 300)
    _link(tree, ramp, "Color", emission, "Color")
    _link(tree, em_strength, "Value", emission, "Strength")

    # absorption layer: wider, thinner, Z-compressed noise (tutorial)
    coord.location.y = 650
    ab_mask, _l2, _r2 = _disk_masks(
        tree, 0, coord, thickness_group,
        thickness_value=cfg.get("absorption_thickness", 0.28),
        radial_from_min=cfg.get("emission_inner_radius", 1.6),
        radial_from_max=cfg.get("absorption_outer_radius", 13.0),
        radial_curve=[(0.0, 0.0), (0.1, 0.8), (0.35, 1.0), (0.7, 0.4),
                      (1.0, 0.0)])
    ab_noise = _noise_detail(
        tree, -1100, coord, spiraling,
        offset=cfg.get("absorption_rotation_offset", 1.7),
        z_compress=6.0,  # tutorial: compress noise Z to 6 for absorption
        large_scale=cfg.get("absorption_large_scale", 1.2),
        large_detail=2.0,
        small_scale=cfg.get("absorption_small_scale", 6.0),
        small_detail=5.0,
        contrast=cfg.get("absorption_noise_contrast", 1.6),
        floor_add=cfg.get("absorption_noise_floor", 0.04),
        spiral_amount=cfg.get("spiral_amount", 2.2) * 0.85,
        spherical_group=spherical, noise_mode=cfg.get("noise_mode", "cartesian"),
        polar_radius_scale=cfg.get("polar_radius_scale", 3.0),
        polar_phi_scale=cfg.get("polar_phi_scale", 0.35),
        polar_theta_scale=cfg.get("polar_theta_scale", 6.0))
    ab_value = add_math(tree, "MULTIPLY", (ab_mask.location.x + 450, -200))
    _link(tree, ab_mask, "Value", ab_value, 0)
    _link(tree, ab_noise, "Value", ab_value, 1)
    ab_density = add_math(
        tree, "MULTIPLY", (ab_value.location.x + 200, -200),
        value2=cfg.get("absorption_strength", 0.9))
    _link(tree, ab_value, "Value", ab_density, 0)

    absorption = tree.nodes.new("ShaderNodeVolumeAbsorption")
    absorption.location = (700, -200)
    absorption.inputs["Color"].default_value = cfg.get(
        "absorption_color", (0.12, 0.04, 0.008, 1.0))  # dark brown
    _link(tree, ab_density, "Value", absorption, "Density")

    add_shader = tree.nodes.new("ShaderNodeAddShader")
    add_shader.location = (850, 50)
    _link(tree, emission, "Emission", add_shader, 0)
    _link(tree, absorption, "Volume", add_shader, 1)
    _link(tree, add_shader, "Shader", out, "Volume")

    spiraling_nodes = [n for n in tree.nodes
                       if n.type == "GROUP" and n.node_tree == spiraling]
    return mat, {"spiraling_nodes": spiraling_nodes,
                 "spherical": spherical, "cartesian": cartesian,
                 "thickness": thickness_group}
