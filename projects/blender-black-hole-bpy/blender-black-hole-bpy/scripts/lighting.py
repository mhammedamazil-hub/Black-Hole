"""World, camera and (the tutorial's deliberate absence of) lights.

Tutorial: default light deleted, World set to absolute black, camera
focal length 300 mm (telescopic), clip start/end adjusted.  The disk is
self-emissive volumetric; the lens shells are refractive.  No light
objects are created by default.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Quaternion, Vector


def setup_world_black(strength=0.0):
    world = bpy.data.worlds.new("BlackWorld")
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputWorld")
    background = tree.nodes.new("ShaderNodeBackground")
    background.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    background.inputs["Strength"].default_value = strength
    tree.links.new(background.outputs["Background"], out.inputs["Surface"])
    scene = bpy.context.scene
    scene.world = world
    return world


def setup_world_navy(strength=1.0):
    """Deep-navy gradient world (v2 look).

    The reference renders (Alaskan FX Gumroad product images for the
    tutorial project file) sit on a deep navy background that lightens
    slightly toward the horizon; the silhouette interior matches it.
    Gradient by view-direction Z: near-black zenith, navy at horizon.
    """
    world = bpy.data.worlds.new("NavyWorld")
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputWorld")
    bg = tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = tree.nodes.new("ShaderNodeTexCoord")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    mr = tree.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.70
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.002, 0.004, 0.010, 1.0)
    ramp.color_ramp.elements[1].color = (0.010, 0.022, 0.055, 1.0)
    mid = ramp.color_ramp.elements.new(0.5)
    mid.color = (0.016, 0.032, 0.075, 1.0)
    tree.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    tree.links.new(sep.outputs["Z"], mr.inputs["Value"])
    tree.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    tree.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene = bpy.context.scene
    scene.world = world
    return world


def setup_camera(focal_mm=300.0, distance=185.0, elevation_deg=11.0,
                 azimuth_deg=0.0, roll_deg=0.0, look_at=(0.0, 0.0, 0.0),
                 clip_start=1.0, clip_end=1200.0, name="Camera",
                 shift_x=0.0, shift_y=0.0):
    """Telescopic camera (tutorial: 300 mm) framing the lens + inner disk."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = focal_mm
    cam_data.shift_x = shift_x
    cam_data.shift_y = shift_y
    cam_data.clip_start = clip_start
    cam_data.clip_end = clip_end

    obj = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(obj)

    elev = math.radians(elevation_deg)
    azim = math.radians(azimuth_deg)
    target = Vector(look_at)
    offset = Vector((
        distance * math.cos(elev) * math.sin(azim),
        -distance * math.cos(elev) * math.cos(azim),
        distance * math.sin(elev),
    ))
    obj.location = target + offset
    direction = target - obj.location
    quat = direction.to_track_quat("-Z", "Y")
    if roll_deg:
        # roll the frame around the camera forward axis (local -Z):
        # diagonals the disk like the tutorial-method reference shots
        quat = quat @ Quaternion((0.0, 0.0, 1.0), math.radians(roll_deg))
    obj.rotation_euler = quat.to_euler()

    bpy.context.scene.camera = obj
    return obj


def add_optional_point_light(name="KeyLight", energy=0.0,
                             location=(30.0, -60.0, 80.0)):
    """Off (energy 0) by default; exists only for experimentation."""
    data = bpy.data.lights.new(name, type="POINT")
    data.energy = energy
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    bpy.context.collection.objects.link(obj)
    return obj
