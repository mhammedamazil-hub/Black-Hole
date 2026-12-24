"""Project-level convenience wrapper.

The canonical implementation lives in the Agent Skill at
``blender-black-hole-bpy/scripts/`` so the skill stays installable on
its own; this wrapper simply forwards to it with project-relative
default output paths.

    python build_blackhole.py --profile preview --render project/renders/x.png
    blender -b --python build_blackhole.py -- --profile final
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "blender-black-hole-bpy", "scripts"))

from build_blackhole import main  # noqa: E402,F401  (skill entry point)

if __name__ == "__main__":
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    main(argv)
