/* Pure camera-project math shared by the WebView editor and local tests. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.CameraCore = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const FPS = 24;
  const DURATION = 5;
  const SOURCE_DURATION = 5;
  const MIN_DURATION = 1;
  const MAX_DURATION = 60;
  const MAX_FPS = 240;
  const SENSOR_WIDTH = 36;
  const DEFAULT_FRAME_WIDTH = 12.55;
  const DEFAULT_END_FRAME_WIDTH = 12.2;
  const DEFAULT_FOCAL_MM = 300;
  const FORMAT = 'gargantua-camera-v1';

  function clamp(value, low, high) {
    return value < low ? low : value > high ? high : value;
  }

  function cloneCamera(camera) {
    return {
      azimuth: camera.azimuth,
      elevation: camera.elevation,
      distance: camera.distance,
      field_of_view: camera.field_of_view,
      roll: camera.roll,
      center: [camera.center[0], camera.center[1]]
    };
  }

  /* Inverse of lighting.setup_camera's frame_width/focal calculation. */
  function cameraFromZip(frameWidth, focalMm, overrides) {
    const focal = focalMm === undefined ? DEFAULT_FOCAL_MM : focalMm;
    const width = frameWidth === undefined ? DEFAULT_FRAME_WIDTH : frameWidth;
    const camera = {
      azimuth: 0,
      elevation: 3,
      distance: width * focal / SENSOR_WIDTH,
      field_of_view: 2 * Math.atan(SENSOR_WIDTH / (2 * focal)) * 180 / Math.PI,
      roll: 11.7,
      center: [0.228, 0.008]
    };
    if (overrides) {
      Object.keys(overrides).forEach(function (key) {
        if (key === 'center') camera.center = [overrides.center[0], overrides.center[1]];
        else camera[key] = overrides[key];
      });
    }
    return camera;
  }

  function defaultCamera() {
    return cameraFromZip(DEFAULT_FRAME_WIDTH, DEFAULT_FOCAL_MM);
  }

  /* Convert editable Distance/FOV to the exact arguments used by the zip. */
  function cameraToZip(camera) {
    const focalMm = (SENSOR_WIDTH / 2) / Math.tan(camera.field_of_view * Math.PI / 360);
    return {
      frame_width: camera.distance * SENSOR_WIDTH / focalMm,
      focal_mm: focalMm,
      azimuth: camera.azimuth,
      elevation: camera.elevation,
      roll: camera.roll,
      center: [camera.center[0], camera.center[1]]
    };
  }

  function defaultProject(options) {
    const duration = options && options.duration !== undefined ? options.duration : DURATION;
    const fps = options && options.fps !== undefined ? options.fps : FPS;
    return {
      format: FORMAT,
      fps: fps,
      duration: duration,
      sensor_width: SENSOR_WIDTH,
      keyframes: [
        { t: 0, camera: cameraFromZip(DEFAULT_FRAME_WIDTH, DEFAULT_FOCAL_MM) },
        { t: duration, camera: cameraFromZip(DEFAULT_END_FRAME_WIDTH, DEFAULT_FOCAL_MM) }
      ],
      segments: [{ index: 0, bezier: [0, 0, 1, 1] }]
    };
  }

  function cubicBezier(x1, y1, x2, y2) {
    function coordinate(t, a, b) {
      const A = 1 - 3 * b + 3 * a;
      const B = 3 * b - 6 * a;
      const C = 3 * a;
      return ((A * t + B) * t + C) * t;
    }
    function slope(t, a, b) {
      const A = 1 - 3 * b + 3 * a;
      const B = 3 * b - 6 * a;
      const C = 3 * a;
      return 3 * A * t * t + 2 * B * t + C;
    }
    return function (x) {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 8; i += 1) {
        const error = coordinate(t, x1, x2) - x;
        if (Math.abs(error) < 1e-6) break;
        const derivative = slope(t, x1, x2);
        if (Math.abs(derivative) < 1e-6) break;
        t = clamp(t - error / derivative, 0, 1);
      }
      if (Math.abs(coordinate(t, x1, x2) - x) > 1e-4) {
        let low = 0;
        let high = 1;
        for (let i = 0; i < 28; i += 1) {
          t = (low + high) / 2;
          if (coordinate(t, x1, x2) < x) low = t;
          else high = t;
        }
      }
      return coordinate(t, y1, y2);
    };
  }

  function cameraAt(project, time) {
    const keys = project.keyframes;
    if (!keys.length) return defaultCamera();
    if (time <= keys[0].t) return cloneCamera(keys[0].camera);
    if (time >= keys[keys.length - 1].t) return cloneCamera(keys[keys.length - 1].camera);
    let index = 0;
    while (index + 1 < keys.length - 1 && keys[index + 1].t <= time) index += 1;
    const left = keys[index];
    const right = keys[index + 1];
    const linear = clamp((time - left.t) / Math.max(right.t - left.t, 1e-6), 0, 1);
    const segment = project.segments[index] || { bezier: [0, 0, 1, 1] };
    const amount = cubicBezier.apply(null, segment.bezier)(linear);
    const result = cloneCamera(left.camera);
    ['azimuth', 'elevation', 'distance', 'field_of_view', 'roll'].forEach(function (key) {
      result[key] = left.camera[key] + (right.camera[key] - left.camera[key]) * amount;
    });
    result.center[0] = left.camera.center[0] + (right.camera.center[0] - left.camera.center[0]) * amount;
    result.center[1] = left.camera.center[1] + (right.camera.center[1] - left.camera.center[1]) * amount;
    return result;
  }

  function finiteCamera(camera) {
    return camera && ['azimuth', 'elevation', 'distance', 'field_of_view', 'roll'].every(function (key) {
      return typeof camera[key] === 'number' && Number.isFinite(camera[key]);
    }) && Array.isArray(camera.center) && camera.center.length === 2 && camera.center.every(function (value) {
      return typeof value === 'number' && Number.isFinite(value);
    });
  }

  function validateProject(project) {
    if (!project || project.format !== FORMAT) throw new Error('Unsupported camera project format');
    if (!Number.isInteger(project.fps) || project.fps <= 0 || project.fps > MAX_FPS) {
      throw new Error('FPS must be a positive integer no greater than ' + MAX_FPS);
    }
    if (!Number.isFinite(project.duration) || project.duration < MIN_DURATION || project.duration > MAX_DURATION) {
      throw new Error('Duration must be between ' + MIN_DURATION + ' and ' + MAX_DURATION + ' seconds');
    }
    if (project.sensor_width !== SENSOR_WIDTH) throw new Error('This project uses the zip 36 mm sensor');
    if (!Array.isArray(project.keyframes) || project.keyframes.length < 2) throw new Error('At least two camera keyframes are required');
    if (!Array.isArray(project.segments) || project.segments.length !== project.keyframes.length - 1) {
      throw new Error('Each keyframe interval needs exactly one easing curve');
    }
    project.keyframes.forEach(function (key, index) {
      if (!Number.isFinite(key.t) || key.t < 0 || key.t > project.duration) throw new Error('Keyframe ' + index + ' is outside the clip');
      if (index && key.t <= project.keyframes[index - 1].t) throw new Error('Keyframe times must be strictly increasing');
      const camera = key.camera;
      if (!finiteCamera(camera)) throw new Error('Keyframe ' + index + ' has invalid camera values');
      if (camera.distance <= 0) throw new Error('Distance must be positive');
      if (camera.field_of_view <= 0 || camera.field_of_view >= 180) throw new Error('Field of view must be between 0 and 180 degrees');
      if (camera.elevation < -90 || camera.elevation > 90) throw new Error('Elevation must be between -90 and 90 degrees');
    });
    project.segments.forEach(function (segment, index) {
      if (segment.index !== index || !Array.isArray(segment.bezier) || segment.bezier.length !== 4) {
        throw new Error('Segment ' + index + ' has an invalid easing curve');
      }
      const b = segment.bezier;
      if (!b.every(Number.isFinite) || b[0] < 0 || b[0] > 1 || b[2] < 0 || b[2] > 1 || b[1] < -1.5 || b[1] > 1.5 || b[3] < -1.5 || b[3] > 1.5) {
        throw new Error('Segment ' + index + ' has an invalid easing curve');
      }
    });
    return true;
  }

  return {
    FPS: FPS,
    DURATION: DURATION,
    SOURCE_DURATION: SOURCE_DURATION,
    MIN_DURATION: MIN_DURATION,
    MAX_DURATION: MAX_DURATION,
    MAX_FPS: MAX_FPS,
    SENSOR_WIDTH: SENSOR_WIDTH,
    FORMAT: FORMAT,
    clamp: clamp,
    cloneCamera: cloneCamera,
    cameraFromZip: cameraFromZip,
    cameraToZip: cameraToZip,
    defaultCamera: defaultCamera,
    defaultProject: defaultProject,
    cubicBezier: cubicBezier,
    cameraAt: cameraAt,
    validateProject: validateProject
  };
});
