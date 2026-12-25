// Unit checks for realone/src/camera.js (pure math, no DOM).
import {
  CLIP_DURATION, defaultKeyframes, defaultSegments, cameraAt, isIdentity,
  previewTransform, clampCam, segmentAt, drawFrame, insertKeyframe, removeKeyframe,
} from '../src/camera.js';

let pass = 0, fail = 0;
const ok = (name, cond, extra = '') => {
  if (cond) { pass++; console.log(`  ok  ${name}`); }
  else { fail++; console.log(`FAIL  ${name} ${extra}`); }
};

// --- identity defaults ---
const kfs = defaultKeyframes();
const eases = defaultSegments();
ok('3 default keyframes at 0 / 2.5 / 5', kfs.length === 3 && kfs[0].t === 0 && kfs[1].t === 2.5 && kfs[2].t === 5);
ok('2 default segments', eases.length === kfs.length - 1);
ok('identity detected', isIdentity(kfs));
ok('non-identity detected', !isIdentity([{ ...kfs[0], z: 1.2 }]));

// --- cameraAt endpoints & midpoint ---
let c = cameraAt(kfs, eases, 0);
ok('t=0 → first kf', c.cx === 0.5 && c.cy === 0.5 && c.z === 1);
c = cameraAt(kfs, eases, 5);
ok('t=5 → last kf', c.z === 1);
c = cameraAt(kfs, eases, -1);
ok('t<0 clamps to first', c.cx === 0.5);
c = cameraAt(kfs, eases, 99);
ok('t>5 clamps to last', c.z === 1);

// linear ease midpoint = halfway (keyframes stay inside the zoom clamp:
// at z=1 the center is locked to 0.5 — the UI enforces the same bounds)
const move = [{ id: 'a', t: 0, cx: 0.5, cy: 0.5, z: 1 }, { id: 'b', t: 4, cx: 0.7, cy: 0.5, z: 2 }];
const lin = [[0, 0, 1, 1]];
c = cameraAt(move, lin, 2);
ok('linear midpoint cx=0.6', Math.abs(c.cx - 0.6) < 1e-9, `got ${c.cx}`);
ok('linear midpoint z=1.5', Math.abs(c.z - 1.5) < 1e-9, `got ${c.z}`);

// ease-in midpoint < linear midpoint (slow start)
const easeIn = [[0.42, 0, 1, 1]];
c = cameraAt(move, easeIn, 2);
ok('ease-in midpoint cx < 0.6', c.cx < 0.6, `got ${c.cx}`);

// ease-out midpoint > linear midpoint
c = cameraAt(move, [[0, 0, 0.58, 1]], 2);
ok('ease-out midpoint cx > 0.6', c.cx > 0.6, `got ${c.cx}`);

// per-segment independence: segment 0 linear, segment 1 ease-in
const two = [
  { id: 'a', t: 0, cx: 0.5, cy: 0.5, z: 1 },
  { id: 'b', t: 2, cx: 0.6, cy: 0.5, z: 2 },
  { id: 'c', t: 4, cx: 0.7, cy: 0.5, z: 2 },
];
const mixed = [[0, 0, 1, 1], [0.42, 0, 1, 1]];
ok('segmentAt(1.0) = 0', segmentAt(two, 1) === 0);
ok('segmentAt(3.0) = 1', segmentAt(two, 3) === 1);
c = cameraAt(two, mixed, 1);
ok('seg0 linear mid = 0.55', Math.abs(c.cx - 0.55) < 1e-9, `got ${c.cx}`);
c = cameraAt(two, mixed, 3);
ok('seg1 ease-in mid between 0.6 and linear 0.65', c.cx > 0.6 && c.cx < 0.65, `got ${c.cx}`);

// --- clampCam keeps window inside frame ---
const cl = clampCam(0.99, 0.01, 2);
ok('clamp z=2 → cx,cy ∈ [0.25,0.75]', cl.cx === 0.75 && cl.cy === 0.25, JSON.stringify(cl));
ok('clamp z≤1 → forced 0.5', clampCam(0.8, 0.2, 1).cx === 0.5);
ok('clamp z ≤ 3', clampCam(0.5, 0.5, 9).z === 3);

// cameraAt output always clamped
c = cameraAt([{ id: 'a', t: 0, cx: 0.99, cy: 0.01, z: 3 }, { id: 'b', t: 5, cx: 0.99, cy: 0.01, z: 3 }], [[0, 0, 1, 1]], 2.5);
ok('cameraAt result clamped at z=3', c.cx <= 1 - 1 / 6 + 1e-9 && c.cy >= 1 / 6 - 1e-9, JSON.stringify(c));

// --- previewTransform ---
const wide = { width: 1600, height: 900 }; // exact 16:9 → no crop
const t0 = previewTransform({ cx: 0.5, cy: 0.5, z: 1 }, wide, 1920, 1080, 0.92);
ok('identity on 16:9 → translate 0 scale 1', t0.replace(/\s/g, '') === 'translate(0.00px,0.00px)scale(1)', t0);

const idAny = previewTransform({ cx: 0.5, cy: 0.5, z: 1 }, { width: 500, height: 900 }, 1920, 1080, 0.92);
ok('identity on tall window still no scale', idAny.includes('scale(1)'), idAny);

const tz = previewTransform({ cx: 0.5, cy: 0.5, z: 2 }, wide, 1920, 1080, 0.92);
ok('zoom 2 → scale(2) with 0 translate (centered)', tz.includes('scale(2)') && tz.includes('translate(0.00px, 0.00px)'), tz);

const tx = previewTransform({ cx: 0.75, cy: 0.5, z: 2 }, wide, 1920, 1080, 0.92);
// cx 0.75 at z=2 on 16:9: px = 0.75*1600 = 1200; center 800 → tx = -2*(1200-800) = -800
ok('pan right → tx = -800px', tx.includes('translate(-800.00px'), tx);

const empty = previewTransform({ cx: 0.5, cy: 0.5, z: 1 }, { width: 0, height: 0 }, 1920, 1080);
ok('zero rect → empty transform', empty === '');

// --- drawFrame call order with a mock ctx ---
const calls = [];
const ctx = {
  save: () => calls.push('save'), restore: () => calls.push('restore'),
  fillRect: (...a) => calls.push(['fillRect', ...a]),
  translate: (...a) => calls.push(['translate', ...a]),
  scale: (...a) => calls.push(['scale', ...a]),
  drawImage: (...a) => calls.push(['drawImage', ...a]),
  set fillStyle(v) { calls.push(['fillStyle', v]); },
};
drawFrame(ctx, {}, { cx: 0.5, cy: 0.5, z: 1 }, 1920, 1080);
const flat = JSON.stringify(calls);
ok('drawFrame: black bg first', flat.indexOf('["fillRect",0,0,1920,1080]') !== -1, flat);
ok('drawFrame: centered identity', flat.includes('["translate",960,540]') && flat.includes('["translate",-960,-540]') && flat.includes('["scale",1,1]'), flat);
ok('drawFrame: drawImage(video,0,0,1920,1080)', flat.includes('["drawImage",{},0,0,1920,1080]'), flat);
ok('drawFrame: save/restore balanced', calls[0] === 'save' && calls[calls.length - 1] === 'restore');

// Keyframe editing preserves kfs.length = eases.length + 1 in every position.
const editable = [
  { id: 'a', t: 1, cx: 0.5, cy: 0.5, z: 1 },
  { id: 'b', t: 2.5, cx: 0.6, cy: 0.5, z: 2 },
  { id: 'c', t: 4, cx: 0.7, cy: 0.5, z: 2 },
];
const editableEases = [[0, 0, 1, 1], [0.42, 0, 1, 1]];
const prepended = insertKeyframe(editable, editableEases, 0, 'pre');
ok('prepend keeps segment invariant', prepended && prepended.kfs.length === 4 && prepended.eases.length === 3);
ok('prepend duplicates the first curve', prepended && prepended.eases[0] === editableEases[0] && prepended.eases[1] === editableEases[0]);
const appended = insertKeyframe(editable, editableEases, 5, 'post');
ok('append keeps segment invariant', appended && appended.kfs.length === 4 && appended.eases.length === 3);
ok('append duplicates the final curve', appended && appended.eases[2] === editableEases[1] && appended.eases.every(Boolean));
const middle = insertKeyframe(editable, editableEases, 1.75, 'mid');
ok('middle insert keeps segment invariant', middle && middle.kfs.length === 4 && middle.eases.length === 3);
ok('middle insert splits only its own segment', middle && middle.eases[1] === editableEases[0] && middle.eases[2] === editableEases[1]);
ok('too-close insertion is rejected', insertKeyframe(editable, editableEases, 1.05, 'near') === null);
ok('remove preserves segment invariant', (() => {
  const result = removeKeyframe(middle.kfs, middle.eases, 'mid');
  return result && result.kfs.length === 3 && result.eases.length === 2 && result.eases.every(Boolean);
})());
ok('cannot remove below two keyframes', removeKeyframe(editable.slice(0, 2), editableEases.slice(0, 1), 'a') === null);

ok('CLIP_DURATION = 5', CLIP_DURATION === 5);

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
