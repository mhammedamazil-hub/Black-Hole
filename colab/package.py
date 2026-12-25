"""Build the downloadable Colab handoff without changing the source zip."""
from __future__ import annotations

import json
from pathlib import Path
import zipfile

from camera_project import default_project

ROOT = Path(__file__).resolve().parents[1]
COLAB = ROOT / "colab"
ORIGINAL_ZIP = ROOT / "modify-black-hole-animation-effects.zip"
OUTPUT = ROOT / "out" / "gargantua-colab-package.zip"


def main() -> None:
    if not ORIGINAL_ZIP.is_file():
        raise FileNotFoundError(ORIGINAL_ZIP)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    example = default_project()
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as package:
        package.writestr("camera-project.json", json.dumps(example, indent=2) + "\n")
        for name in ("render_camera.py", "camera_project.py", "Realone_Render.ipynb", "README.txt", "README.md"):
            package.write(COLAB / name, arcname=name)
        package.write(ORIGINAL_ZIP, arcname=ORIGINAL_ZIP.name)
    print(OUTPUT)


if __name__ == "__main__":
    main()
