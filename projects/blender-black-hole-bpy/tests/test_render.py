"""Tiny end-to-end render test: builds the test profile, renders a
160x90 frame at 4 samples and asserts a readable PNG comes out.

Run with pytest (pip ``bpy``) or ``blender -b --python tests/test_render.py``.
"""
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "blender-black-hole-bpy", "scripts"))

import bpy  # noqa: E402
import build_blackhole  # noqa: E402
import rendering  # noqa: E402


def _is_png(path):
    with open(path, "rb") as fh:
        return fh.read(8) == b"\x89PNG\r\n\x1a\n"


def test_tiny_render():
    cfg = build_blackhole.Config(profile="test", samples=4,
                                 resolution_x=160, resolution_y=90,
                                 no_compositor=True)
    build_blackhole.build_scene(cfg)
    scene = bpy.context.scene
    # the test profile's 8 shells at 160x90 render in a few seconds
    out = os.path.join(tempfile.mkdtemp(), "tiny.png")
    rendering.render_still(scene, out)
    assert os.path.exists(out)
    assert os.path.getsize(out) > 1_000
    assert _is_png(out)


if __name__ == "__main__":
    test_tiny_render()
    print("test_render: ALL PASSED")
