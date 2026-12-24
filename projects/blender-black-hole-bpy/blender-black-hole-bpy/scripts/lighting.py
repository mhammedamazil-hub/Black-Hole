"""World, camera and (the tutorial's deliberate absence of) lights.

Tutorial: default light deleted, World set to absolute black, camera
focal length 300 mm (telescopic), clip start/end adjusted.  The disk is
self-emissive volumetric; the lens shells are refractive.  No light
objects are created by default.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector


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


def setup_camera(focal_mm=300.0, distance=185.0, elevation_deg=11.0,
                 azimuth_deg=0.0, look_at=(0.0, 0.0, 0.0),
                 clip_start=1.0, clip_end=1200.0, name="Camera"):
    """Telescopic camera (tutorial: 300 mm) framing the lens + inner disk."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = focal_mm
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
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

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
