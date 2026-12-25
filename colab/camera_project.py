"""Validate and sample the Android camera exchange format (no Blender dependency).

The JSON is deliberately separate from the archived renderer. The wrapper uses
its values to call the zip's own lighting.setup_camera for every output frame.
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any

FPS = 24
DURATION = 5.0
SOURCE_DURATION = 5.0
MIN_DURATION = 1.0
MAX_DURATION = 60.0
MAX_FPS = 240
SENSOR_WIDTH = 36.0
DEFAULT_FRAME_WIDTH = 12.55
DEFAULT_END_FRAME_WIDTH = 12.2
DEFAULT_FOCAL_MM = 300.0
FORMAT = "gargantua-camera-v1"


def clamp(value: float, low: float, high: float) -> float:
    return low if value < low else high if value > high else value


def camera_from_zip(frame_width: float = DEFAULT_FRAME_WIDTH,
                    focal_mm: float = DEFAULT_FOCAL_MM,
                    **overrides: Any) -> dict[str, Any]:
    """Convert the zip's lens parameters to editable Distance/FOV values."""
    camera = {
        "azimuth": 0.0,
        "elevation": 3.0,
        "distance": frame_width * focal_mm / SENSOR_WIDTH,
        "field_of_view": math.degrees(2.0 * math.atan(SENSOR_WIDTH / (2.0 * focal_mm))),
        "roll": 11.7,
        "center": [0.228, 0.008],
    }
    for key, value in overrides.items():
        if key == "center":
            camera["center"] = [float(value[0]), float(value[1])]
        else:
            camera[key] = float(value)
    return camera


def default_camera() -> dict[str, Any]:
    return camera_from_zip()


def camera_to_zip(camera: dict[str, Any]) -> dict[str, Any]:
    """Return arguments accepted by the unmodified zip lighting.setup_camera."""
    focal_mm = (SENSOR_WIDTH / 2.0) / math.tan(math.radians(camera["field_of_view"]) / 2.0)
    return {
        "frame_width": camera["distance"] * SENSOR_WIDTH / focal_mm,
        "focal": focal_mm,
        "azimuth": camera["azimuth"],
        "elevation": camera["elevation"],
        "roll": camera["roll"],
        "center": tuple(camera["center"]),
    }


def default_project(duration: float = DURATION, fps: int = FPS) -> dict[str, Any]:
    # animate.py's original camera push-in is 12.55 -> 12.2; custom timing
    # stretches that move over the requested clip while preserving its shape.
    return {
        "format": FORMAT,
        "fps": fps,
        "duration": duration,
        "sensor_width": SENSOR_WIDTH,
        "keyframes": [
            {"t": 0.0, "camera": camera_from_zip(DEFAULT_FRAME_WIDTH, DEFAULT_FOCAL_MM)},
            {"t": duration, "camera": camera_from_zip(DEFAULT_END_FRAME_WIDTH, DEFAULT_FOCAL_MM)},
        ],
        "segments": [{"index": 0, "bezier": [0.0, 0.0, 1.0, 1.0]}],
    }


def load_project(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        project = json.load(handle)
    validate_project(project)
    return project


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_project(project: dict[str, Any]) -> bool:
    if not isinstance(project, dict) or project.get("format") != FORMAT:
        raise ValueError("Unsupported camera project format")
    if (not isinstance(project.get("fps"), int) or isinstance(project.get("fps"), bool) or
            project["fps"] <= 0 or project["fps"] > MAX_FPS):
        raise ValueError(f"FPS must be a positive integer no greater than {MAX_FPS}")
    if (not _finite_number(project.get("duration")) or
            not MIN_DURATION <= project["duration"] <= MAX_DURATION):
        raise ValueError(f"Duration must be between {MIN_DURATION:g} and {MAX_DURATION:g} seconds")
    if not _finite_number(project.get("sensor_width")) or abs(project["sensor_width"] - SENSOR_WIDTH) > 1e-6:
        raise ValueError("This project uses the zip 36 mm sensor")
    keys = project.get("keyframes")
    segments = project.get("segments")
    if not isinstance(keys, list) or len(keys) < 2:
        raise ValueError("At least two camera keyframes are required")
    if not isinstance(segments, list) or len(segments) != len(keys) - 1:
        raise ValueError("Each keyframe interval needs exactly one easing curve")
    previous_time = None
    for index, key in enumerate(keys):
        if not isinstance(key, dict) or not _finite_number(key.get("t")):
            raise ValueError(f"Keyframe {index} has an invalid time")
        if key["t"] < 0 or key["t"] > project["duration"]:
            raise ValueError(f"Keyframe {index} is outside the clip")
        if previous_time is not None and key["t"] <= previous_time:
            raise ValueError("Keyframe times must be strictly increasing")
        previous_time = key["t"]
        camera = key.get("camera")
        if not isinstance(camera, dict):
            raise ValueError(f"Keyframe {index} has no camera")
        for channel in ("azimuth", "elevation", "distance", "field_of_view", "roll"):
            if not _finite_number(camera.get(channel)):
                raise ValueError(f"Keyframe {index} has an invalid {channel}")
        if camera["distance"] <= 0:
            raise ValueError("Distance must be positive")
        if not 0 < camera["field_of_view"] < 180:
            raise ValueError("Field of view must be between 0 and 180 degrees")
        if not -90 <= camera["elevation"] <= 90:
            raise ValueError("Elevation must be between -90 and 90 degrees")
        center = camera.get("center")
        if not isinstance(center, (list, tuple)) or len(center) != 2 or not all(_finite_number(v) for v in center):
            raise ValueError(f"Keyframe {index} has an invalid frame centre")
    for index, segment in enumerate(segments):
        bezier = segment.get("bezier") if isinstance(segment, dict) else None
        if not isinstance(segment, dict) or segment.get("index") != index:
            raise ValueError("Segment indices must be sequential")
        if not isinstance(bezier, list) or len(bezier) != 4 or not all(_finite_number(v) for v in bezier):
            raise ValueError(f"Segment {index} has an invalid easing curve")
        if not (0 <= bezier[0] <= 1 and 0 <= bezier[2] <= 1 and
                -1.5 <= bezier[1] <= 1.5 and -1.5 <= bezier[3] <= 1.5):
            raise ValueError(f"Segment {index} has an invalid easing curve")
    return True


def cubic_bezier(x1: float, y1: float, x2: float, y2: float, x: float) -> float:
    """CSS-style cubic Bézier easing, solved with Newton + bisection fallback."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0

    def coordinate(t: float, a: float, b: float) -> float:
        a1 = 1.0 - 3.0 * b + 3.0 * a
        b1 = 3.0 * b - 6.0 * a
        c1 = 3.0 * a
        return ((a1 * t + b1) * t + c1) * t

    def slope(t: float, a: float, b: float) -> float:
        a1 = 1.0 - 3.0 * b + 3.0 * a
        b1 = 3.0 * b - 6.0 * a
        c1 = 3.0 * a
        return 3.0 * a1 * t * t + 2.0 * b1 * t + c1

    t = x
    for _ in range(8):
        error = coordinate(t, x1, x2) - x
        if abs(error) < 1e-6:
            break
        derivative = slope(t, x1, x2)
        if abs(derivative) < 1e-6:
            break
        t = clamp(t - error / derivative, 0.0, 1.0)
    if abs(coordinate(t, x1, x2) - x) > 1e-4:
        low, high = 0.0, 1.0
        for _ in range(28):
            t = (low + high) / 2.0
            if coordinate(t, x1, x2) < x:
                low = t
            else:
                high = t
    return coordinate(t, y1, y2)


def sample_camera(project: dict[str, Any], time: float) -> dict[str, Any]:
    """Interpolate all editable channels using the segment's own easing curve."""
    validate_project(project)
    keys = project["keyframes"]
    if time <= keys[0]["t"]:
        return copy.deepcopy(keys[0]["camera"])
    if time >= keys[-1]["t"]:
        return copy.deepcopy(keys[-1]["camera"])
    index = 0
    while index + 1 < len(keys) - 1 and keys[index + 1]["t"] <= time:
        index += 1
    left, right = keys[index], keys[index + 1]
    linear = clamp((time - left["t"]) / max(right["t"] - left["t"], 1e-6), 0.0, 1.0)
    bezier = project["segments"][index]["bezier"]
    amount = cubic_bezier(*bezier, linear)
    result = copy.deepcopy(left["camera"])
    for channel in ("azimuth", "elevation", "distance", "field_of_view", "roll"):
        result[channel] = left["camera"][channel] + (right["camera"][channel] - left["camera"][channel]) * amount
    result["center"] = [
        left["camera"]["center"][axis] + (right["camera"]["center"][axis] - left["camera"]["center"][axis]) * amount
        for axis in (0, 1)
    ]
    return result


def frame_count(project: dict[str, Any]) -> int:
    validate_project(project)
    count = int(round(project["duration"] * project["fps"]))
    if count < 2:
        raise ValueError("The project must produce at least two frames")
    return count
