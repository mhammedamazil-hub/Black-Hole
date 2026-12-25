"""Shader node trees for the bpy black hole.

lens_material        nested-shell Refraction BSDF whose IOR falls off with distance
horizon_material     zero-strength emission
standin_material     checkerboard emission in spherical coordinates
disk_material        volumetric emission + absorption accretion disk
"""
import bpy

# Lens constants. 2.8 / 1.4 / -0.5 / 64 / 1.74 / 22 / 0.9 / 2.37 / 4 are from the narration.
# RAMP_WHITE is only described as "something pretty high": calibrated, see video-walkthrough.md.
LENS_R2_GAIN = 2.8
LENS_OFFSET = 1.4
LENS_INV_POWER = -0.5
LENS_POWER = 1.74
LENS_GAIN = 22.0
LENS_BLEND = 0.9
RAMP_WHITE = 14.6
RAMP_WHITE_UNTIL = 0.95   # ramp stays white until here, black at 1.0 (calibrated with RAMP_WHITE)
# lens_model="geodesic" (our addition): IOR = 1 + A * cos(theta)^K * (r + C)^-P, least-squares
# fitted to exact Schwarzschild deflection. Accuracy: references/shader-node-configurations.md
GEODESIC = {"A": 0.293, "K": 1.7614, "C": 0.8781, "P": 0.9423}
HALO_FROM = (2.37, 4.0)
HALO_TO = (2.0, 1.0)


class Graph:
    """Small helper: sockets or numbers in, output socket out."""

    def __init__(self, tree):
        self.tree, self.nodes, self.links = tree, tree.nodes, tree.links
        self.column = 0

    def feed(self, socket, value):
        if value is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.links.new(value, socket)
        else:
            socket.default_value = value

    def node(self, kind, label="", loc=None, **props):
        node = self.nodes.new(kind)
        node.label = label
        if loc is None:
            self.column += 1
            loc = (self.column * 190, -(self.column % 4) * 60)
        node.location = loc
        for key, value in props.items():
            setattr(node, key, value)
        return node

    def math(self, op, a, b=None, label="", clamp=False):
        node = self.node("ShaderNodeMath", label, operation=op, use_clamp=clamp)
        self.feed(node.inputs[0], a)
        self.feed(node.inputs[1], b)
        return node.outputs[0]

    def vmath(self, op, a, b=None, label=""):
        node = self.node("ShaderNodeVectorMath", label, operation=op)
        self.feed(node.inputs[0], a)
        self.feed(node.inputs[1], b)
        return node.outputs["Value" if op in {"LENGTH", "DOT_PRODUCT", "DISTANCE"} else "Vector"]

    def map_range(self, value, src, dst, label="", clamp=True):
        node = self.node("ShaderNodeMapRange", label, clamp=clamp)
        for name, v in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (value, *src, *dst)):
            self.feed(node.inputs[name], v)
        return node.outputs["Result"]

    def curve(self, value, points, label=""):
        node = self.node("ShaderNodeFloatCurve", label)
        curve = node.mapping.curves[0]
        while len(curve.points) < len(points):
            curve.points.new(0.5, 0.5)
        for point, xy in zip(curve.points, points):
            point.location = xy
            point.handle_type = "AUTO_CLAMPED"
        node.mapping.update()
        self.feed(node.inputs["Value"], value)
        return node.outputs["Value"]

    def group(self, tree, label="", **inputs):
        node = self.node("ShaderNodeGroup", label or tree.name)
        node.node_tree = tree
        for name, value in inputs.items():
            self.feed(node.inputs[name], value)
        return node

    def musgrave(self, vector, scale, detail, dimension, label="", lacunarity=2.0, kind="MULTIFRACTAL"):
        """Musgrave settings on the Noise Texture that replaced it in Blender 4.1.

        roughness = lacunarity ** -dimension, detail = musgrave_detail - 1 (Blender manual).
        """
        node = self.node("ShaderNodeTexNoise", label, noise_dimensions="3D", noise_type=kind)
        if hasattr(node, "normalize"):
            node.normalize = False
        self.feed(node.inputs["Vector"], vector)
        self.feed(node.inputs["Scale"], scale)
        self.feed(node.inputs["Detail"], max(detail - 1.0, 0.0))
        self.feed(node.inputs["Roughness"], lacunarity ** -dimension)
        self.feed(node.inputs["Lacunarity"], lacunarity)
        return node.outputs[0]


def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    graph = Graph(mat.node_tree)
    out = graph.nodes.new("ShaderNodeOutputMaterial")
    return mat, graph, out


# --------------------------------------------------------------------------- coordinate groups
def _group(name, inputs, outputs):
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name], None, None, None
    tree = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for label, kind, default in inputs:
        sock = tree.interface.new_socket(label, in_out="INPUT", socket_type=kind)
        if default is not None:
            sock.default_value = default
    for label, kind in outputs:
        tree.interface.new_socket(label, in_out="OUTPUT", socket_type=kind)
    graph = Graph(tree)
    gin, gout = tree.nodes.new("NodeGroupInput"), tree.nodes.new("NodeGroupOutput")
    return tree, graph, gin, gout


def spherical_group():
    """Vector -> Radius, Theta (from +Z), Phi (around Z). Same maths as the author's download."""
    tree, g, gin, gout = _group("Spherical Coordinates", [("Vector", "NodeSocketVector", None)],
                                [("Radius", "NodeSocketFloat"), ("Theta", "NodeSocketFloat"), ("Phi", "NodeSocketFloat")])
    if g:
        vec = gin.outputs["Vector"]
        sep = g.node("ShaderNodeSeparateXYZ")
        g.feed(sep.inputs[0], vec)
        flat = g.node("ShaderNodeCombineXYZ")
        g.feed(flat.inputs["X"], sep.outputs["X"])
        g.feed(flat.inputs["Y"], sep.outputs["Y"])
        g.feed(gout.inputs["Radius"], g.vmath("LENGTH", vec))
        g.feed(gout.inputs["Theta"], g.math("ARCTAN2", g.vmath("LENGTH", flat.outputs[0]), sep.outputs["Z"]))
        g.feed(gout.inputs["Phi"], g.math("ARCTAN2", sep.outputs["Y"], sep.outputs["X"]))
        gout.location = (g.column * 190 + 220, 0)
    return tree


def cartesian_group():
    tree, g, gin, gout = _group("Cartesian Coordinates",
                                [(n, "NodeSocketFloat", None) for n in ("Radius", "Theta", "Phi")],
                                [("Vector", "NodeSocketVector")])
    if g:
        r, theta, phi = (gin.outputs[n] for n in ("Radius", "Theta", "Phi"))
        ring = g.math("MULTIPLY", r, g.math("SINE", theta))
        xyz = g.node("ShaderNodeCombineXYZ")
        g.feed(xyz.inputs["X"], g.math("MULTIPLY", ring, g.math("COSINE", phi)))
        g.feed(xyz.inputs["Y"], g.math("MULTIPLY", ring, g.math("SINE", phi)))
        g.feed(xyz.inputs["Z"], g.math("MULTIPLY", r, g.math("COSINE", theta)))
        g.feed(gout.inputs["Vector"], xyz.outputs[0])
        xyz.location = (g.column * 190 + 200, 0)
        gout.location = (g.column * 190 + 420, 0)
    return tree


def spiraling_group():
    """Object coords -> streaked, spiralling noise coords (the tutorial's "spiraling" group).

    Phi is squeezed (long streaks), twisted by sqrt(radius), and offset per noise texture.
    Seam Fix folds Phi with |x| so the atan2 seam at +-180 deg disappears (our addition).
    """
    tree, g, gin, gout = _group("spiraling",
                                [("Vector", "NodeSocketVector", None), ("Random Rotation", "NodeSocketFloat", 0.0),
                                 ("Streak", "NodeSocketFloat", 0.2), ("Twist", "NodeSocketFloat", 3.0),
                                 ("Z Squash", "NodeSocketFloat", 2.0), ("Seam Fix", "NodeSocketFloat", 1.0)],
                                [("Vector", "NodeSocketVector")])
    if g:
        polar = g.group(spherical_group(), Vector=gin.outputs["Vector"])
        root = g.math("POWER", polar.outputs["Radius"], 0.5, "radius ^ 0.5")
        twist = g.map_range(root, (0.0, 4.0), (0.0, gin.outputs["Twist"]), "0 .. twist", clamp=False)
        phi = g.math("ADD", g.math("ADD", polar.outputs["Phi"], twist), gin.outputs["Random Rotation"], "twist + random")
        wrapped = g.math("SUBTRACT", g.math("FLOORED_MODULO", g.math("ADD", phi, 3.14159265), 6.2831853), 3.14159265, "wrap")
        folded = g.math("ABSOLUTE", wrapped, None, "seam fix")
        mix = g.node("ShaderNodeMix", "seam fix on/off", data_type="FLOAT")
        g.feed(mix.inputs[0], gin.outputs["Seam Fix"])
        g.feed(mix.inputs[2], wrapped)
        g.feed(mix.inputs[3], folded)
        streak = g.math("MULTIPLY", mix.outputs[0], gin.outputs["Streak"], "phi * streak")
        # Random Rotation also offsets the squeezed angle so every texture samples new noise.
        streak = g.math("ADD", streak, gin.outputs["Random Rotation"], "decorrelate")
        cart = g.group(cartesian_group(), Radius=polar.outputs["Radius"], Theta=polar.outputs["Theta"], Phi=streak)
        squash = g.node("ShaderNodeCombineXYZ", "1, 1, z squash")
        squash.inputs["X"].default_value = squash.inputs["Y"].default_value = 1.0
        g.feed(squash.inputs["Z"], gin.outputs["Z Squash"])
        g.feed(gout.inputs["Vector"], g.vmath("MULTIPLY", cart.outputs[0], squash.outputs[0], "flatten Z"))
        gout.location = (g.column * 190 + 220, 0)
    return tree


# --------------------------------------------------------------------------- lens / horizon / stand-in
def lens_material(model="tutorial", count=64, ramp_white=RAMP_WHITE, halo=True, radial_normals=True):
    """Refraction BSDF for every shell.

    model: "tutorial"       narrated node chain, ramp calibrated against the video stills
           "geodesic"       smooth fit to Schwarzschild deflection (recommended for accuracy)
           "schwarzschild"  raw per-shell index of the metric; shows shell-edge combing
    """
    mat, g, out = new_material("Lens " + model)
    coord = g.node("ShaderNodeTexCoord")
    radius = g.vmath("LENGTH", coord.outputs["Object"], label="distance from centre")

    normal = None
    if radial_normals:  # exact sphere normals instead of interpolated ones (our addition)
        world = g.node("ShaderNodeVectorTransform", "object -> world", vector_type="VECTOR",
                       convert_from="OBJECT", convert_to="WORLD")
        g.feed(world.inputs[0], coord.outputs["Object"])
        flip = g.map_range(g.node("ShaderNodeNewGeometry").outputs["Backfacing"], (0, 1), (1, -1), "face the ray")
        scale = g.node("ShaderNodeVectorMath", "", operation="SCALE")
        g.feed(scale.inputs[0], g.vmath("NORMALIZE", world.outputs[0]))
        g.feed(scale.inputs["Scale"], flip)
        normal = scale.outputs[0]

    if model == "schwarzschild":
        attr = g.node("ShaderNodeAttribute", "per-shell IOR from Geometry Nodes", attribute_name="bh_ior")
        ior = attr.outputs["Fac"]
    elif model == "geodesic":
        fit = GEODESIC
        incoming = normal or g.node("ShaderNodeNewGeometry").outputs["Normal"]
        view = g.node("ShaderNodeNewGeometry").outputs["Incoming"]
        cosine = g.math("ABSOLUTE", g.vmath("DOT_PRODUCT", incoming, view, "cos(theta)"))
        fall = g.math("POWER", g.math("ADD", radius, fit["C"], "r + C"), -fit["P"], "^ -P")
        bend = g.math("MULTIPLY", g.math("POWER", cosine, fit["K"], "^ K"), fall)
        # keep total bending constant when the shell count changes (fit was made with 64)
        ior = g.math("ADD", g.math("MULTIPLY", bend, fit["A"] * 64.0 / count, "* A"), 1.0, "+ 1")
    else:
        x = g.math("MULTIPLY", g.math("POWER", radius, 2.0, "squared fall-off"), LENS_R2_GAIN, "* 2.8")
        x = g.math("POWER", g.math("SUBTRACT", x, LENS_OFFSET, "- 1.4"), LENS_INV_POWER, "^ -0.5")
        weight = g.node("ShaderNodeLayerWeight", "edge fix")
        weight.inputs["Blend"].default_value = LENS_BLEND
        g.feed(weight.inputs["Normal"], normal)
        ramp = g.node("ShaderNodeValToRGB", "white = %g" % ramp_white)
        first, last = ramp.color_ramp.elements
        first.position, first.color = RAMP_WHITE_UNTIL, (ramp_white,) * 3 + (1.0,)
        last.position, last.color = 1.0, (0.0, 0.0, 0.0, 1.0)
        g.feed(ramp.inputs[0], weight.outputs["Facing"])
        x = g.math("MULTIPLY", x, ramp.outputs["Color"], "* ramp")
        x = g.math("DIVIDE", x, float(count), "/ shell count")
        # The extra factor is 1 for 64 shells and keeps the total bending equal for other counts.
        gain = LENS_GAIN * (count / 64.0) ** (LENS_POWER - 1.0)
        x = g.math("MULTIPLY", g.math("POWER", x, LENS_POWER, "^ 1.74"), gain, "* 22")
        ior = g.math("ADD", x, 1.0, "+ 1")

    refraction = g.node("ShaderNodeBsdfRefraction", distribution="BECKMANN")
    refraction.inputs["Roughness"].default_value = 0.0
    refraction.inputs["Color"].default_value = (1, 1, 1, 1)
    g.feed(refraction.inputs["IOR"], ior)
    g.feed(refraction.inputs["Normal"], normal)
    if halo and model == "tutorial":  # the other two lenses form a photon ring on their own
        # Gain is applied per crossing, so fewer shells need a larger step (2 for 64 shells).
        peak = HALO_TO[0] ** (64.0 / count)
        g.feed(refraction.inputs["Color"], g.map_range(radius, HALO_FROM, (peak, HALO_TO[1]), "halo: 2 -> 1"))
    g.feed(out.inputs["Surface"], refraction.outputs[0])
    out.location = (g.column * 190 + 220, 0)
    return mat


def horizon_material():
    mat, g, out = new_material("Event Horizon")
    em = g.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0, 0, 0, 1)
    em.inputs["Strength"].default_value = 0.0
    g.feed(out.inputs["Surface"], em.outputs[0])
    return mat


def standin_material():
    mat, g, out = new_material("Disk Stand-in Checker")
    coord = g.node("ShaderNodeTexCoord")
    polar = g.group(spherical_group(), Vector=coord.outputs["Object"])
    xyz = g.node("ShaderNodeCombineXYZ")
    g.feed(xyz.inputs["X"], polar.outputs["Radius"])
    g.feed(xyz.inputs["Y"], polar.outputs["Theta"])
    g.feed(xyz.inputs["Z"], g.math("MULTIPLY", polar.outputs["Phi"], 5.0 / 3.14159265 * 1.6, "phi *"))
    checker = g.node("ShaderNodeTexChecker")
    checker.inputs["Color1"].default_value = (0.9, 0.9, 0.9, 1)
    checker.inputs["Color2"].default_value = (0.12, 0.12, 0.12, 1)
    checker.inputs["Scale"].default_value = 1.0
    g.feed(checker.inputs["Vector"], xyz.outputs[0])
    em = g.node("ShaderNodeEmission")
    g.feed(em.inputs["Color"], checker.outputs["Color"])
    g.feed(out.inputs["Surface"], em.outputs[0])
    out.location = (g.column * 190 + 220, 0)
    return mat


# --------------------------------------------------------------------------- accretion disk
# Which numbers were stated and which were tuned: references/shader-node-configurations.md
DISK = {
    "inner": 3.1, "outer": 12.5,
    "emission_strength": 85.0, "emission_color": (1.0, 0.54, 0.29, 1.0),
    "absorption_density": 13.0, "absorption_color": (0.16, 0.07, 0.035, 1.0),
    # x: 0 = inner radius, 1 = outer radius
    "emission_falloff": [(0.0, 0.0), (0.04, 0.10), (0.10, 0.62), (0.18, 1.0), (0.36, 0.64), (0.62, 0.24), (0.84, 0.05), (1.0, 0.0)],
    "absorption_falloff": [(0.0, 0.0), (0.03, 0.9), (0.3, 0.9), (0.65, 0.7), (1.0, 0.0)],
    "height_curve": [(0.0, 1.0), (0.5, 1.0), (0.62, 0.72), (0.8, 0.2), (1.0, 0.0)],
    # |z| is multiplied by this, so larger numbers mean a thinner disk
    "emission_thickness": (3.4, 28.0), "absorption_thickness": (2.4, 14.0),
    # every noise is (scale, musgrave detail, musgrave dimension)
    "thickness_noise": (1.3, 7.0, 0.2),
    "emission_noise": ((0.5, 4.0, 0.6), (2.6, 7.0, 0.2), (18.0, 4.0, 0.12)),
    "absorption_noise": ((0.65, 4.0, 0.6), (3.0, 7.0, 0.25), (14.0, 3.5, 0.12)),
    "emission_floor": 0.05, "contrast": 2.0,
    "absorption_floor": 0.03, "absorption_contrast": 1.5,
    # near-side whitening, in WORLD space so it stays put while the disk spins (0 = off)
    "front_white": 0.0, "front_color": (1.0, 0.82, 0.66, 1.0), "front_gain": 1.0,
    "streak": 0.27, "twist": 3.0, "z_squash": 6.0, "seam_fix": 1.0,
}


def disk_material(**overrides):
    cfg = {**DISK, **overrides}
    mat, g, out = new_material("Accretion Disk")
    coord = g.node("ShaderNodeTexCoord").outputs["Object"]
    radius = g.vmath("LENGTH", coord, label="distance from centre")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.feed(sep.inputs[0], coord)
    height = sep.outputs["Z"]
    swirl_tree = spiraling_group()

    def swirl(seed, squash=cfg["z_squash"], streak=cfg["streak"]):
        return g.group(swirl_tree, "spiraling #%g" % seed, **{
            "Vector": coord, "Random Rotation": seed, "Streak": streak, "Twist": cfg["twist"],
            "Z Squash": squash, "Seam Fix": cfg["seam_fix"]}).outputs[0]

    def mask(falloff, thickness, seed, reach):
        """Donut mask x height mask. A Musgrave drives thickness, so the surface is ragged."""
        donut = g.map_range(radius, (cfg["inner"], cfg["outer"] * reach), (0, 1), "donut")
        donut = g.curve(donut, falloff, "radial fall-off")
        thick = g.musgrave(swirl(seed, 2.0), *cfg["thickness_noise"], "thickness noise")
        thick = g.map_range(thick, (0.2, 4.0), thickness, "thickness")
        z = g.math("ABSOLUTE", g.math("MULTIPLY", height, thick, "z * thickness"))
        z = g.map_range(z, (-1.0, 1.0), (0.0, 1.0), "|z| -> curve")
        return g.math("MULTIPLY", donut, g.curve(z, cfg["height_curve"], "height fall-off"), "donut * height")

    def clouds(seeds, noises, floor, contrast):
        big, mid, small = (g.musgrave(swirl(seed), *noise, name + " noise")
                           for seed, noise, name in zip(seeds, noises, ("large", "medium", "fine")))
        value = g.math("MULTIPLY", g.math("ADD", big, floor), g.math("ADD", mid, floor), "large * medium")
        value = g.math("MULTIPLY", value, g.math("ADD", small, floor), "* fine")
        return g.math("POWER", g.math("MAXIMUM", value, 0.0), contrast, "contrast")

    emission = g.math("MULTIPLY", mask(cfg["emission_falloff"], cfg["emission_thickness"], 11.3, 1.0),
                      clouds((0.0, 4.1, 8.7), cfg["emission_noise"], cfg["emission_floor"], cfg["contrast"]), "emission mask")
    emission = g.math("MULTIPLY", emission, cfg["emission_strength"], "* strength")
    absorption = g.math("MULTIPLY", mask(cfg["absorption_falloff"], cfg["absorption_thickness"], 23.9, 1.15),
                        clouds((15.2, 19.6, 27.4), cfg["absorption_noise"], cfg["absorption_floor"], cfg["absorption_contrast"]), "absorption mask")
    absorption = g.math("MULTIPLY", absorption, cfg["absorption_density"], "* density")

    em = g.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = cfg["emission_color"]
    if cfg["front_white"] > 0.0 or cfg["front_gain"] != 1.0:
        # the camera sits on -Y, so negative world Y is the band crossing in front of the hole
        world = g.node("ShaderNodeSeparateXYZ")
        g.feed(world.inputs[0], g.node("ShaderNodeNewGeometry").outputs["Position"])
        front = g.map_range(world.outputs["Y"], (-2.5, 0.8), (1.0, 0.0), "near side")
        mix = g.node("ShaderNodeMix")
        mix.data_type = "RGBA"
        g.feed(mix.inputs[0], g.math("MULTIPLY", front, cfg["front_white"], "front white"))
        mix.inputs[6].default_value = cfg["emission_color"]
        mix.inputs[7].default_value = cfg["front_color"]
        g.feed(em.inputs["Color"], mix.outputs[2])
        boost = g.math("ADD", 1.0, g.math("MULTIPLY", front, cfg["front_gain"] - 1.0), "front gain")
        emission = g.math("MULTIPLY", emission, boost, "boosted emission")
    g.feed(em.inputs["Strength"], emission)
    ab = g.node("ShaderNodeVolumeAbsorption")
    ab.inputs["Color"].default_value = cfg["absorption_color"]
    g.feed(ab.inputs["Density"], absorption)
    add = g.node("ShaderNodeAddShader")
    g.feed(add.inputs[0], em.outputs[0])
    g.feed(add.inputs[1], ab.outputs[0])
    g.feed(out.inputs["Volume"], add.outputs[0])
    out.location = (g.column * 190 + 220, 0)
    return mat
