"""World and camera. The disk is the only light source: there are no lamps in this scene."""
import math

import bpy
from mathutils import Matrix, Vector


RING_GLOW = 0.003


def setup_world(stars=0.0, seed=0.0, ring_glow=RING_GLOW):
    """Near-black world.

    The tutorial sets the world to absolute black. We keep 0.003 of warm light: far too dark to
    see directly, but rays that skim the shadow leave the lens ~1000x amplified by the halo
    and turn it into the thin photon ring. Captured rays hit the horizon and stay black.
    stars > 0 adds a procedural star field (our addition): it is sampled with the refracted
    ray direction, so the lens visibly distorts it."""
    world = bpy.data.worlds.new("Black Hole World")
    bpy.context.scene.world = world
    world.use_nodes = True
    n, l = world.node_tree.nodes, world.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputWorld")
    bg = n.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (1.0, 0.42, 0.20, 1) if ring_glow else (0, 0, 0, 1)
    bg.inputs["Strength"].default_value = ring_glow
    l.new(bg.outputs[0], out.inputs["Surface"])
    if stars:
        coord = n.new("ShaderNodeTexCoord")
        cells = n.new("ShaderNodeTexVoronoi")
        cells.voronoi_dimensions = "4D"
        cells.inputs["W"].default_value = seed
        cells.inputs["Scale"].default_value = 420.0
        l.new(coord.outputs["Generated"], cells.inputs["Vector"])
        dot = n.new("ShaderNodeMapRange")
        dot.inputs["From Min"].default_value, dot.inputs["From Max"].default_value = 0.20, 0.0
        l.new(cells.outputs["Distance"], dot.inputs["Value"])
        pick = n.new("ShaderNodeSeparateColor")
        l.new(cells.outputs["Color"], pick.inputs[0])
        rare = n.new("ShaderNodeMath")
        rare.operation = "POWER"
        rare.inputs[1].default_value = 4.0
        l.new(pick.outputs[0], rare.inputs[0])
        mult = n.new("ShaderNodeMath")
        mult.operation = "MULTIPLY"
        l.new(dot.outputs["Result"], mult.inputs[0])
        l.new(rare.outputs[0], mult.inputs[1])
        gain = n.new("ShaderNodeMath")
        gain.operation = "MULTIPLY"
        gain.inputs[1].default_value = stars
        l.new(mult.outputs[0], gain.inputs[0])
        tint = n.new("ShaderNodeBlackbody")
        temp = n.new("ShaderNodeMapRange")
        temp.inputs["To Min"].default_value, temp.inputs["To Max"].default_value = 3500.0, 11000.0
        l.new(pick.outputs[1], temp.inputs["Value"])
        l.new(temp.outputs["Result"], tint.inputs[0])
        sky = n.new("ShaderNodeBackground")
        l.new(tint.outputs[0], sky.inputs["Color"])
        l.new(gain.outputs[0], sky.inputs["Strength"])
        both = n.new("ShaderNodeAddShader")
        l.new(bg.outputs[0], both.inputs[0])
        l.new(sky.outputs[0], both.inputs[1])
        l.new(both.outputs[0], out.inputs["Surface"])
    return world


def setup_camera(frame_width=11.7, elevation=3.0, azimuth=0.0, roll=11.7, center=(0.228, -0.0065),
                 focal=300.0, collection=None):
    """300 mm telephoto camera, placed so `frame_width` scene units fill the frame.

    elevation  degrees above the disk plane
    roll       degrees the disk appears to rise towards the right
    center     where the hole sits, as a fraction of frame width from the image centre (+x right, +y up)
    """
    data = bpy.data.cameras.new("Camera")
    data.lens = focal
    data.sensor_width = 36.0
    distance = frame_width * focal / data.sensor_width
    data.clip_start = max(distance * 0.05, 0.1)
    data.clip_end = distance * 20.0
    data.shift_x, data.shift_y = -center[0], -center[1]
    cam = bpy.data.objects.new("Camera", data)
    (collection or bpy.context.scene.collection).objects.link(cam)
    e, a = math.radians(elevation), math.radians(azimuth)
    position = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * distance
    look = (-position).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world = Matrix.Translation(position) @ look @ Matrix.Rotation(-math.radians(roll), 4, "Z")
    cam["bh_distance"] = distance
    bpy.context.scene.camera = cam
    return cam
