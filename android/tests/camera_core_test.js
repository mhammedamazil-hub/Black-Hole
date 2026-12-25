'use strict';
const assert = require('assert');
const Core = require('../app/src/main/assets/editor-core.js');

const project = Core.defaultProject();
assert.strictEqual(Core.validateProject(project), true);
assert.strictEqual(project.keyframes.length, 2);
assert.strictEqual(project.segments.length, 1);
const startZip = Core.cameraToZip(project.keyframes[0].camera);
const endZip = Core.cameraToZip(project.keyframes[1].camera);
assert(Math.abs(startZip.frame_width - 12.55) < 1e-9);
assert(Math.abs(startZip.focal_mm - 300) < 1e-9);
assert(Math.abs(endZip.frame_width - 12.2) < 1e-9);
const middle = Core.cameraAt(project, 2.5);
assert(Math.abs(middle.distance - 103.125) < 1e-5);
assert(Math.abs(Core.cubicBezier(0, 0, 1, 1)(0.25) - 0.25) < 1e-6);
assert.strictEqual(Core.cubicBezier(0, 0, 1, 1)(0), 0);
assert.strictEqual(Core.cubicBezier(0, 0, 1, 1)(1), 1);

// Each interval owns its curve; changing one must not alter the other.
const three = Core.defaultProject();
three.keyframes = [
  { t: 0, camera: Core.defaultCamera() },
  { t: 2.5, camera: Object.assign(Core.defaultCamera(), { azimuth: 20 }) },
  { t: 5, camera: Object.assign(Core.defaultCamera(), { azimuth: 40 }) }
];
three.segments = [
  { index: 0, bezier: [0, 0, 1, 1] },
  { index: 1, bezier: [0.42, 0, 0.58, 1] }
];
const firstMiddle = Core.cameraAt(three, 1.25).azimuth;
const secondMiddle = Core.cameraAt(three, 3.0).azimuth;
assert(Math.abs(firstMiddle - 10) < 1e-5);
assert(secondMiddle < 24 && secondMiddle > 20);
three.segments[1].bezier = [0, 0, 1, 1];
assert(Math.abs(Core.cameraAt(three, 3.0).azimuth - 24) < 1e-5);
assert(Math.abs(Core.cameraAt(three, 1.25).azimuth - firstMiddle) < 1e-5);

const customTiming = Core.defaultProject({ duration: 60, fps: 60 });
assert.strictEqual(Core.validateProject(customTiming), true);
assert.strictEqual(customTiming.keyframes[1].t, 60);
assert(Math.abs(Core.cameraAt(customTiming, 30).distance - 103.125) < 1e-5);
const invalidTiming = Core.defaultProject({ duration: 61, fps: 60 });
assert.throws(() => Core.validateProject(invalidTiming), /Duration/);
const invalidFps = Core.defaultProject({ duration: 5, fps: 241 });
assert.throws(() => Core.validateProject(invalidFps), /FPS/);

const invalid = Core.defaultProject();
invalid.segments = [];
assert.throws(() => Core.validateProject(invalid), /easing/);
const badTime = Core.defaultProject();
badTime.keyframes[1].t = -1;
assert.throws(() => Core.validateProject(badTime), /outside/);
console.log('Android camera core tests passed');
