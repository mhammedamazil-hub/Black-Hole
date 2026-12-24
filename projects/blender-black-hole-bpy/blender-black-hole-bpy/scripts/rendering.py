"""Render settings and the compositor stack.

Tutorial settings reproduced: Cycles, 128 samples, Filmic +
Medium High Contrast, transmission/total bounces = 2 x shell count
(128 for 64 shells), volume step rate 0.1, volume max steps 64,
adaptive noise threshold 0.1 with denoising.  Compositor: Glare
(Streaks/High), Gaussian blur ~50 px added at ~0.1, Gaussian blur
~750 px hue-shifted to blue added on top (sizes scale with resolution).
The compositor targets the Blender <=4.4 node API; on newer versions
(where the old compositor was replaced) it is skipped with a warning
and the raw render is used.
"""
from __future__ import annotations

import bpy


def setup_render(scene, *, engine="CYCLES", device="CPU", samples=128,
                 resolution_x=1920, resolution_y=1080,
                 shell_count=64, adaptive_threshold=0.01,
                 view_transform="Filmic", look="Medium High Contrast",
                 volume_step_rate=0.1, volume_max_steps=64,
                 film_transparent=False, bounce_multiplier=2):
    scene.render.engine = engine
    scene.render.resolution_x = resolution_x
    scene.render.resolution_y = resolution_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = film_transparent

    cycles = scene.cycles
    cycles.device = device  # CPU in CI / headless; 'GPU' locally if wanted
    cycles.samples = samples
    try:
        cycles.use_adaptive_sampling = True
        cycles.adaptive_threshold = adaptive_threshold
    except Exception:
        pass
    cycles.use_denoising = True
    try:
        cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    # Tutorial bounces (panel reads, frames f0076/f0090): Total 128,
    # Transmission 128 (= 2 x 64 shells), Diffuse 4, Glossy 4,
    # Volume 0, Transparent 8.  ``bounce_multiplier`` defaults to the
    # faithful 2; raise it only if a future Blender truncates rays.
    path = bounce_multiplier * int(shell_count)
    cycles.max_bounces = path
    cycles.transmission_bounces = path
    cycles.diffuse_bounces = 4
    cycles.glossy_bounces = 4
    cycles.volume_bounces = 0
    cycles.transparent_max_bounces = 8
    cycles.volume_step_rate = volume_step_rate        # tutorial: 0.1
    cycles.volume_max_steps = volume_max_steps        # tutorial: 64
    cycles.volume_min_step = 0.0

    vs = scene.view_settings
    try:
        vs.view_transform = view_transform
    except Exception:
        pass  # newer Blender defaults (AgX); keep whatever is available
    try:
        vs.look = look
    except Exception:
        pass
    try:
        vs.exposure = 0.0
        vs.gamma = 1.0
    except Exception:
        pass
    return scene


def setup_compositor(scene, *, blur_small_px=50, blur_large_px=750,
                     glare_mix=-0.77, glare_threshold=1.0, glare_fade=0.9,
                     small_mix_factor=0.06, large_mix_factor=0.035,
                     blue_hue=1.0):
    """Build the tutorial bloom stack. Returns True if built."""
    try:
        scene.use_nodes = True
        tree = scene.node_tree
    except Exception as exc:  # Blender >= 5: new compositor architecture
        print(f"[compositor] skipped (legacy compositor unavailable): {exc}")
        return False
    if tree is None:
        print("[compositor] skipped: no node tree")
        return False
    tree.nodes.clear()

    rlayers = tree.nodes.new("CompositorNodeRLayers")
    rlayers.location = (-800, 0)
    composite = tree.nodes.new("CompositorNodeComposite")
    composite.location = (1200, 0)
    viewer = tree.nodes.new("CompositorNodeViewer")
    viewer.location = (1200, -300)

    glare = tree.nodes.new("CompositorNodeGlare")
    glare.location = (-500, 0)
    glare.glare_type = "STREAKS"
    glare.quality = "HIGH"
    glare.color_modulation = 0.0
    glare.mix = glare_mix
    glare.threshold = glare_threshold
    glare.fade = glare_fade
    tree.links.new(rlayers.outputs["Image"], glare.inputs["Image"])

    # small bloom: blur ~50px, add at ~0.1
    blur1 = tree.nodes.new("CompositorNodeBlur")
    blur1.location = (-200, 200)
    blur1.filter_type = "GAUSS"
    blur1.size_x = int(blur_small_px)
    blur1.size_y = int(blur_small_px)
    tree.links.new(glare.outputs["Image"], blur1.inputs["Image"])

    mix1 = tree.nodes.new("CompositorNodeMixRGB")
    mix1.location = (100, 0)
    mix1.blend_type = "ADD"
    mix1.inputs["Fac"].default_value = small_mix_factor
    tree.links.new(glare.outputs["Image"], mix1.inputs[1])
    tree.links.new(blur1.outputs["Image"], mix1.inputs[2])

    # large bloom: blur ~750px, hue-shift orange -> blue, add
    blur2 = tree.nodes.new("CompositorNodeBlur")
    blur2.location = (-200, -300)
    blur2.filter_type = "GAUSS"
    blur2.size_x = int(blur_large_px)
    blur2.size_y = int(blur_large_px)
    tree.links.new(glare.outputs["Image"], blur2.inputs["Image"])

    hue = tree.nodes.new("CompositorNodeHueSat")
    hue.location = (100, -300)
    if "Hue" in hue.inputs:
        hue.inputs["Hue"].default_value = blue_hue
    if "Saturation" in hue.inputs:
        hue.inputs["Saturation"].default_value = 1.0
    tree.links.new(blur2.outputs["Image"], hue.inputs[0])

    mix2 = tree.nodes.new("CompositorNodeMixRGB")
    mix2.location = (500, 0)
    mix2.blend_type = "ADD"
    mix2.inputs["Fac"].default_value = large_mix_factor
    tree.links.new(mix1.outputs["Image"], mix2.inputs[1])
    tree.links.new(hue.outputs["Image"], mix2.inputs[2])

    tree.links.new(mix2.outputs["Image"], composite.inputs["Image"])
    tree.links.new(mix2.outputs["Image"], viewer.inputs["Image"])
    return True


def render_still(scene, filepath):
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    return filepath
