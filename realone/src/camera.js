/* Camera keyframe math for the /realone player.
 *
 * The look (shader/grade/rotation/speed) is the original baked render and is
 * never touched here — only WHERE the 2D camera frames the clip over time.
 * A keyframe list plus one easing bezier per segment between keyframes
 * produces the camera path; identity keyframes render exactly the original.
 */
import { cubicBezier } from './easing-core.js';

const CLIP_DURATION = 5; // matches Transport's DURATION (original clip length)

/** @returns {{t:number, cx:number, cy:number, z:number, id:string}[]} */
function defaultKeyframes() {
  return [
    { id: 'k0', t: 0,   cx: 0.5, cy: 0.5, z: 1 },
    { id: 'k1', t: 2.5, cx: 0.5, cy: 0.5, z: 1 },
    { id: 'k2', t: 5,   cx: 0.5, cy: 0.5, z: 1 },
  ];
}

/** One easing bezier per segment: [x1, y1, x2, y2]. Linear by default. */
function defaultSegments() {
  return [[0, 0, 1, 1], [0, 0, 1, 1]];
}

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

/** Keep the framed window fully inside the clip at the given zoom. */
function clampCam(cx, cy, z) {
  const half = 1 / (2 * Math.max(1, z));
  return {
    cx: clamp(cx, half, 1 - half),
    cy: clamp(cy, half, 1 - half),
    z: clamp(z, 1, 3),
  };
}

function lerp(a, b, p) {
  return a + (b - a) * p;
}

/** Index of the segment containing time t (segment i spans keyframes i → i+1). */
function segmentAt(kfs, t) {
  let i = 0;
  while (i < kfs.length - 2 && kfs[i + 1].t <= t) i++;
  return i;
}

/**
 * Camera placement at time t: interpolate each channel across the segment
 * using that segment's own easing curve.
 */
function cameraAt(kfs, eases, t) {
  const n = kfs.length;
  if (n === 0) return { cx: 0.5, cy: 0.5, z: 1 };
  if (n === 1 || t <= kfs[0].t) return clampCam(kfs[0].cx, kfs[0].cy, kfs[0].z);
  if (t >= kfs[n - 1].t) {
    const last = kfs[n - 1];
    return clampCam(last.cx, last.cy, last.z);
  }
  const i = segmentAt(kfs, t);
  const a = kfs[i];
  const b = kfs[i + 1];
  const span = b.t - a.t || 1;
  const u = clamp((t - a.t) / span, 0, 1);
  const ease = eases[i] || [0, 0, 1, 1];
  const p = cubicBezier(ease[0], ease[1], ease[2], ease[3])(u);
  return clampCam(
    lerp(a.cx, b.cx, p),
    lerp(a.cy, b.cy, p),
    lerp(a.z, b.z, p),
  );
}

/**
 * Insert a keyframe while preserving the one-ease-per-segment invariant.
 * The new keyframe inherits the camera value at the insertion time, so the
 * preview does not jump. Returns null when the requested time is too close
 * to an existing keyframe.
 */
function insertKeyframe(kfs, eases, t, id) {
  const time = clamp(t, 0, CLIP_DURATION);
  const at = kfs.findIndex((k) => k.t > time);
  const idx = at === -1 ? kfs.length : at;
  if (idx > 0 && time - kfs[idx - 1].t < 0.12) return null;
  if (idx < kfs.length && kfs[idx].t - time < 0.12) return null;

  const cam = cameraAt(kfs, eases, time);
  const kf = { id, t: time, ...cam };
  const nextKfs = [...kfs];
  nextKfs.splice(idx, 0, kf);
  const nextEases = [...eases];
  const linear = [0, 0, 1, 1];
  if (idx === 0) {
    // Splitting the first segment keeps its curve on both sides.
    nextEases.splice(0, 0, eases[0] ?? linear);
  } else if (idx === kfs.length) {
    // Appending after the last keyframe extends the final segment.
    nextEases.splice(idx - 1, 0, eases[idx - 2] ?? linear);
  } else {
    // Splitting segment idx-1 keeps one curve on each side.
    nextEases.splice(idx, 0, eases[idx - 1] ?? linear);
  }
  return { kfs: nextKfs, eases: nextEases, kf };
}

/** Remove a keyframe and its corresponding segment, keeping two keyframes minimum. */
function removeKeyframe(kfs, eases, id) {
  if (kfs.length <= 2) return null;
  const i = kfs.findIndex((k) => k.id === id);
  if (i === -1) return null;
  const nextKfs = kfs.filter((k) => k.id !== id);
  const nextEases = [...eases];
  nextEases.splice(i === kfs.length - 1 ? i - 1 : i, 1);
  return { kfs: nextKfs, eases: nextEases, index: i };
}

/** True when every keyframe is the original framing → no transform at all. */
function isIdentity(kfs) {
  return kfs.every(
    (k) => Math.abs(k.cx - 0.5) < 1e-6 && Math.abs(k.cy - 0.5) < 1e-6 && Math.abs(k.z - 1) < 1e-6,
  );
}

/**
 * CSS transform that frames video-fraction (cx, cy) at zoom z inside the
 * player element, composing with the original object-fit: cover crop
 * (object-position x = posX). Returns '' when the camera is identity so the
 * default view stays byte-for-byte the original.
 */
function previewTransform(cam, rect, videoW, videoH, posX) {
  if (!videoW || !videoH || !rect || rect.width === 0 || rect.height === 0) return '';
  const pos = posX === undefined ? 0.92 : posX;
  const va = videoW / videoH;
  const dispW = Math.max(rect.width, rect.height * va);
  const dispH = dispW / va;
  const contentLeft = (rect.width - dispW) * pos;
  const contentTop = (rect.height - dispH) * 0.5;
  const px = contentLeft + cam.cx * dispW;
  const py = contentTop + cam.cy * dispH;
  const tx = -cam.z * (px - rect.width / 2);
  const ty = -cam.z * (py - rect.height / 2);
  return `translate(${tx.toFixed(2)}px, ${ty.toFixed(2)}px) scale(${cam.z})`;
}

/** Draw one camera-mapped frame onto the export canvas (16:9 source). */
function drawFrame(ctx, video, cam, w, h) {
  ctx.save();
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, w, h);
  ctx.translate(w / 2, h / 2);
  ctx.scale(cam.z, cam.z);
  ctx.translate(-cam.cx * w, -cam.cy * h);
  ctx.drawImage(video, 0, 0, w, h);
  ctx.restore();
}

export {
  CLIP_DURATION,
  defaultKeyframes,
  defaultSegments,
  clamp,
  clampCam,
  segmentAt,
  cameraAt,
  insertKeyframe,
  removeKeyframe,
  isIdentity,
  previewTransform,
  drawFrame,
};
