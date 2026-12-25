const assert = require('node:assert/strict');
const core = require('./core.js');

function close(actual, expected, epsilon = 1e-6) {
  assert.ok(Math.abs(actual - expected) <= epsilon, `${actual} != ${expected}`);
}

const project = core.defaultProject();
assert.equal(core.validateProject(project), true);
assert.equal(project.duration, 5);
assert.equal(project.fps, 24);

const custom = core.defaultProject(60, 60);
assert.equal(core.validateProject(custom), true);
assert.equal(custom.keyframes[1].t, 60);
assert.throws(() => core.validateProject(core.defaultProject(61, 60)), /Duration/);
assert.throws(() => core.validateProject(core.defaultProject(5, 241)), /FPS/);
assert.throws(() => core.validateProject({ ...project, format: 'wrong' }), /format/);

const mapped = core.cameraToLocal(project.keyframes[0].camera);
close(mapped.az, -90);
close(mapped.el, 3);
close(mapped.dist, project.keyframes[0].camera.distance / (16 / 9));
close(mapped.fov, project.keyframes[0].camera.field_of_view);
close(mapped.roll, -11.7);
close(mapped.cx, 0.5 + 0.228);
close(mapped.cy, 0.5 - 0.008 * (16 / 9));

const segmented = core.defaultProject(10, 30);
segmented.keyframes = [
  { t: 0, camera: { ...segmented.keyframes[0].camera, azimuth: 0 } },
  { t: 5, camera: { ...segmented.keyframes[0].camera, azimuth: 10 } },
  { t: 10, camera: { ...segmented.keyframes[0].camera, azimuth: 30 } },
];
segmented.segments = [
  { index: 0, bezier: [0, 1, 1, 1] },
  { index: 1, bezier: [0, 0, 1, 1] },
];
close(core.cameraAt(segmented, 2.5).azimuth, 8.75, 1e-4);
close(core.cameraAt(segmented, 7.5).azimuth, 20, 1e-4);
segmented.segments[1].bezier = [0, 1, 1, 1];
assert.ok(core.cameraAt(segmented, 7.5).azimuth > 20);

const missingSegment = core.defaultProject();
missingSegment.segments = [];
assert.throws(() => core.validateProject(missingSegment), /easing curve/);

console.log('Local renderer core tests passed');
