"""Cycles settings, colour management, compositor, rendering and validation (Blender 4.2 - 5.x).

Also works on a saved scene:
    blender -b blackhole.blend --python rendering.py -- --check
    blender -b blackhole.blend --python rendering.py -- --render out.png --res 1280x720 --samples 16
"""
import argparse
import json
import math
import os
import sys
import time

import bpy


def configure_cycles(shells=64, samples=128, noise_threshold=0.1, resolution=(1920, 1080),
                     step_rate=0.25, max_steps=64, device="AUTO", denoise=True):
    """step_rate 0.25 fits the cylinder domain. The tutorial used 0.1 on a far larger cube."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = noise_threshold > 0
    c.adaptive_threshold = max(noise_threshold, 1e-4)
    c.adaptive_min_samples = min(8, samples)   # empty sky stops early, the disk keeps sampling
    # Each shell is crossed twice, so 64 shells need 128 bounces or the lens turns black.
    c.max_bounces = c.transmission_bounces = 2 * shells
    c.volume_bounces = 0
    c.volume_step_rate = step_rate
    c.volume_max_steps = max_steps
    if hasattr(c, "volume_biased"):     # Blender 5.x defaults to unbiased null scattering
        c.volume_biased = True
    c.sample_clamp_direct, c.sample_clamp_indirect = 0.0, 10.0
    c.use_denoising = denoise
    if denoise:
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_input_passes = "RGB"
    c.device = "GPU" if device != "CPU" and _enable_gpu() else "CPU"
    r = scene.render
    r.resolution_x, r.resolution_y = resolution
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "16"
    r.use_persistent_data = False
    return c


def _enable_gpu():
    prefs = bpy.context.preferences.addons.get("cycles")
    if not prefs:
        return False
    prefs = prefs.preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except (TypeError, RuntimeError):
            continue
        found = [d for d in prefs.devices if d.type == kind]
        for device in found:
            device.use = True
        if found:
            return True
    return False


def configure_color(exposure=0.0, look="Medium High Contrast"):
    view = bpy.context.scene.view_settings
    view.view_transform = "Filmic"
    try:
        view.look = look
    except TypeError:
        view.look = "Filmic - " + look
    view.exposure = exposure
    view.gamma = 1.0


def configure_compositor(resolution_x=1920, streak_strength=0.06, streak_threshold=2.0, soft=0.1,
                         haze=0.105, haze_hue=0.05, haze_saturation=1.0, haze_value=1.0):
    """Streaks -> add 50 px blur (x0.1) -> add 750 px blur pushed to blue (HD pixel sizes)."""
    scene = bpy.context.scene
    legacy = hasattr(scene, "node_tree") and not hasattr(scene, "compositing_node_group")
    if legacy:
        scene.use_nodes = True
        tree = scene.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("CompositorNodeComposite")
    else:
        tree = bpy.data.node_groups.new("Black Hole Compositor", "CompositorNodeTree")
        tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        scene.compositing_node_group = tree
        out = tree.nodes.new("NodeGroupOutput")
    n, l = tree.nodes, tree.links
    px = resolution_x / 1920.0

    def choose(node, prop, socket, legacy_value, menu_value):
        if hasattr(node, prop):
            setattr(node, prop, legacy_value)
        else:
            node.inputs[socket].default_value = menu_value

    def blur(size, x, y):
        node = n.new("CompositorNodeBlur")
        choose(node, "filter_type", "Type", "GAUSS", "Gaussian")
        size = max(1.0, size * px)
        if "Size" in node.inputs and hasattr(node.inputs["Size"].default_value, "__len__"):
            node.inputs["Size"].default_value = (size, size)
        else:
            node.size_x = node.size_y = int(size)
        node.location = (x, y)
        node.label = "Gaussian %d px" % size
        l.new(layers.outputs["Image"], node.inputs["Image"])
        return node

    def add(base, extra, factor, x, label):
        if bpy.app.version < (4, 5, 0):  # older compositors only accept their own Mix node
            node = n.new("CompositorNodeMixRGB")
            a, b, result = 1, 2, 0
        else:
            node = n.new("ShaderNodeMix")
            node.data_type = "RGBA"
            a, b, result = 6, 7, 2
        node.blend_type = "ADD"
        node.inputs[0].default_value = factor
        node.location, node.label = (x, 0), label
        l.new(base, node.inputs[a])
        l.new(extra, node.inputs[b])
        return node.outputs[result]

    layers = n.new("CompositorNodeRLayers")
    layers.location = (-600, 0)
    glare = n.new("CompositorNodeGlare")
    glare.location, glare.label = (-250, 80), "Streaks"
    choose(glare, "glare_type", "Type", "STREAKS", "Streaks")
    choose(glare, "quality", "Quality", "HIGH", "High")
    for name, value in (("Threshold", streak_threshold), ("Strength", streak_strength), ("Fade", 0.86),
                        ("Color Modulation", 0.0), ("Streaks", 4), ("Streaks Angle", 0.0)):
        if name in glare.inputs:
            glare.inputs[name].default_value = value
    if "Strength" not in glare.inputs:  # Blender < 4.4 stores these as properties
        glare.threshold, glare.mix, glare.fade = streak_threshold, streak_strength - 1.0, 0.86
        glare.color_modulation, glare.streaks, glare.angle_offset = 0.0, 4, 0.0
    l.new(layers.outputs["Image"], glare.inputs["Image"])

    image = add(glare.outputs["Image"], blur(50, -250, -350).outputs[0], soft, 120, "soft glow")
    hsv = n.new("CompositorNodeHueSat")
    hsv.location, hsv.label = (60, -600), "push haze to blue"
    for name, value in (("Hue", haze_hue), ("Saturation", haze_saturation), ("Value", haze_value)):
        if name in hsv.inputs:
            hsv.inputs[name].default_value = value
        else:
            setattr(hsv, "color_" + name.lower(), value)
    l.new(blur(750, -250, -650).outputs[0], hsv.inputs["Image"])
    image = add(image, hsv.outputs[0], haze, 420, "blue haze")
    out.location = (760, 0)
    l.new(image, out.inputs[0])
    viewer = n.new("CompositorNodeViewer")
    viewer.location = (760, -220)
    l.new(image, viewer.inputs[0])
    scene.render.use_compositing = True
    return tree


def render_still(path):
    """Render, save and return (seconds, path). Raises if Blender produced no file."""
    scene = bpy.context.scene
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    start = time.time()
    bpy.ops.render.render(write_still=True)
    if not os.path.exists(path):
        raise RuntimeError("Blender did not write " + path)
    return time.time() - start, path


def compositor_tree(scene=None):
    scene = scene or bpy.context.scene
    return getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None)


def set_output(resolution=None, samples=None, noise_threshold=None):
    """Change quality of a saved scene. Compositor blurs are in pixels, so they follow the width."""
    scene = bpy.context.scene
    if resolution:
        ratio = resolution[0] / scene.render.resolution_x
        scene.render.resolution_x, scene.render.resolution_y = resolution
        tree = compositor_tree(scene)
        for node in (tree.nodes if tree else []):
            if node.bl_idname == "CompositorNodeBlur":
                if hasattr(node.inputs["Size"].default_value, "__len__"):
                    node.inputs["Size"].default_value = [v * ratio for v in node.inputs["Size"].default_value]
                else:
                    node.size_x, node.size_y = int(node.size_x * ratio), int(node.size_y * ratio)
    if samples:
        scene.cycles.samples = samples
        scene.cycles.adaptive_min_samples = min(8, samples)
    if noise_threshold is not None:
        scene.cycles.adaptive_threshold = noise_threshold


def validate_scene(shells=None):
    """Return a list of (check, ok, detail). Works on a freshly opened .blend."""
    checks = []
    if shells is None:
        shells = int(bpy.data.objects["Lens"].get("bh_shells", 64)) if "Lens" in bpy.data.objects else 64

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), str(detail)))

    scene = bpy.context.scene
    for name in ("Lens", "shell", "Event Horizon", "Accretion Disk", "Disk Stand-in", "Camera"):
        check("object: " + name, name in bpy.data.objects)
    lens = bpy.data.objects.get("Lens")
    if lens:
        graph = bpy.context.evaluated_depsgraph_get()
        mesh = lens.evaluated_get(graph).to_mesh()
        base = len(bpy.data.objects["shell"].data.vertices)
        check("lens realizes every shell", len(mesh.vertices) == base * shells,
              "%d verts = %d x %d" % (len(mesh.vertices), base, shells))
        radii = [mesh.vertices[i].co.length for i in range(0, len(mesh.vertices), base)]
        check("shells grow outwards", radii == sorted(radii), "%.3f .. %.2f" % (radii[0], radii[-1]))
        check("per-shell IOR attribute", "bh_ior" in mesh.attributes)
    wanted = {"Lens": ("Surface", "BSDF_REFRACTION"), "Event Horizon": ("Surface", "EMISSION"),
              "Accretion Disk": ("Volume", "ADD_SHADER")}
    for name, (socket, kind) in wanted.items():
        obj = bpy.data.objects.get(name)
        mat = obj.data.materials[0] if obj and obj.data.materials else None
        out = next((n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None) if mat else None
        links = out.inputs[socket].links if out else []
        check("%s: %s output connected" % (name, socket), links and links[0].from_node.type == kind,
              links[0].from_node.type if links else "unlinked")
        if mat:
            check("%s: no invalid links" % name, all(l.is_valid for l in mat.node_tree.links),
                  "%d nodes, %d links" % (len(mat.node_tree.nodes), len(mat.node_tree.links)))
    check("engine is Cycles", scene.render.engine == "CYCLES", scene.render.engine)
    check("enough bounces for the shells", scene.cycles.transmission_bounces >= 2 * shells and
          scene.cycles.max_bounces >= 2 * shells, scene.cycles.transmission_bounces)
    check("no lamps (disk is the only light)", not [o for o in scene.objects if o.type == "LIGHT"])
    check("Filmic view transform", scene.view_settings.view_transform == "Filmic", scene.view_settings.look)
    return checks


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="rendering.py")
    p.add_argument("--check", action="store_true", help="validate the open scene")
    p.add_argument("--render", help="write a still to this PNG, plus a .json with settings and time")
    p.add_argument("--res")
    p.add_argument("--samples", type=int)
    p.add_argument("--threshold", type=float)
    args = p.parse_args(argv)
    set_output(tuple(int(v) for v in args.res.lower().split("x")) if args.res else None, args.samples, args.threshold)
    checks = validate_scene()
    for name, ok, detail in checks:
        print("%s  %-44s %s" % ("PASS" if ok else "FAIL", name, detail))
    print("VALIDATION", "OK" if all(c[1] for c in checks) else "FAILED", "(%d checks)" % len(checks))
    if not all(c[1] for c in checks):
        sys.exit(1)
    if args.render:
        seconds, path = render_still(args.render)
        scene = bpy.context.scene
        info = {"file": os.path.basename(path), "bytes": os.path.getsize(path), "seconds": round(seconds, 1),
                "width": scene.render.resolution_x, "height": scene.render.resolution_y,
                "samples": scene.cycles.samples, "noise_threshold": round(scene.cycles.adaptive_threshold, 4),
                "device": scene.cycles.device, "blender": bpy.app.version_string,
                "lens": bpy.data.objects["Lens"].data.materials[0].name, "source": os.path.basename(bpy.data.filepath),
                "checks": [{"name": n, "ok": o, "detail": d} for n, o, d in checks]}
        with open(os.path.splitext(path)[0] + ".json", "w") as handle:
            json.dump(info, handle, indent=2)
        print("RENDERED %.1fs %s" % (seconds, path))


if __name__ == "__main__":
    main()
