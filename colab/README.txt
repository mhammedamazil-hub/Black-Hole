GARGANTUA COLAB CAMERA PACKAGE

1. Open Realone_Render.ipynb in Google Colab.
2. Select a GPU runtime and run all cells.
3. Upload this gargantua-colab-package.zip when prompted.

Contents:
  camera-project.json                     Android camera keyframes/easing
  modify-black-hole-animation-effects.zip original archive, unchanged
  render_camera.py                       separate Blender wrapper
  camera_project.py                      JSON validation/interpolation
  Realone_Render.ipynb                   Colab workflow

The wrapper imports the archive's own animate.py, lighting.py and rendering.py.
It does not edit the archive. The Android source-video preview is a reference
and optional 2D framing guide, not a true 3D render; Colab performs the render.

See README.md in the repository's colab/ directory for details and the raw
Cycles encoding option.
