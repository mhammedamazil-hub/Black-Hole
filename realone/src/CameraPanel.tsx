import { useCallback, useEffect, useRef, useState } from 'react';
import type { CSSProperties, PointerEvent as ReactPointerEvent, RefObject } from 'react';
import { Camera, ChevronDown, Download, Plus, Trash2, X } from 'lucide-react';
import CurveEditor from './CurveEditor';
import './camera.css';
import {
  CLIP_DURATION,
  cameraAt,
  defaultKeyframes,
  defaultSegments,
  drawFrame,
  insertKeyframe,
  removeKeyframe,
  isIdentity,
  previewTransform,
} from './camera';
import type { Bezier, Keyframe } from './camera';

type Sel = { kind: 'seg'; i: number } | { kind: 'kf'; id: string };

const PRESETS: { name: string; bez: Bezier }[] = [
  { name: 'Linear', bez: [0, 0, 1, 1] },
  { name: 'Ease in', bez: [0.42, 0, 1, 1] },
  { name: 'Ease out', bez: [0, 0, 0.58, 1] },
  { name: 'In-out', bez: [0.42, 0, 0.58, 1] },
  { name: 'Snap out', bez: [0.19, 1, 0.22, 1] },
  { name: 'Overshoot', bez: [0.34, 1.56, 0.64, 1] },
];

const sameBezier = (a: Bezier, b: Bezier) => a.every((v, i) => Math.abs(v - b[i]) < 0.01);

function uid() {
  return `k${Math.random().toString(36).slice(2, 9)}`;
}

function saveBlob(file: Blob, name: string) {
  const url = URL.createObjectURL(file);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 30_000);
}

function pickMime(): string | null {
  if (typeof MediaRecorder === 'undefined') return null;
  const types = ['video/mp4;codecs=avc1.42E01E', 'video/mp4', 'video/webm;codecs=vp9', 'video/webm'];
  return types.find((t) => MediaRecorder.isTypeSupported(t)) ?? null;
}

function seekTo(video: HTMLVideoElement, time: number) {
  return new Promise<void>((resolve) => {
    if (Math.abs(video.currentTime - time) < 0.001) {
      resolve();
      return;
    }
    const done = () => {
      video.removeEventListener('seeked', done);
      resolve();
    };
    video.addEventListener('seeked', done);
    video.currentTime = time;
    window.setTimeout(done, 800);
  });
}

/**
 * Additive camera-keyframe panel for the original player.
 * The clip's look, rotation and speed stay exactly as shipped in the zip —
 * this only frames the camera: keyframes (first / middle / …) each own their
 * segment, and every segment gets its own easing graph.
 */
export default function CameraPanel({ video }: { video: RefObject<HTMLVideoElement | null> }) {
  const [open, setOpen] = useState(false);
  const [kfs, setKfs] = useState<Keyframe[]>(defaultKeyframes);
  const [eases, setEases] = useState<Bezier[]>(defaultSegments);
  const [sel, setSel] = useState<Sel>({ kind: 'seg', i: 0 });
  const [playhead, setPlayhead] = useState(0);
  const [rendering, setRendering] = useState<number | null>(null);
  const [status, setStatus] = useState('');
  const dragRef = useRef<{ id: string; grabT: number; rectW: number; moved: boolean } | null>(null);
  const busyRef = useRef(false);
  const mime = useRef<string | null>(null);
  if (mime.current === null) mime.current = pickMime();

  const selKf = sel.kind === 'kf' ? kfs.find((k) => k.id === sel.id) ?? null : null;
  const selSeg = sel.kind === 'seg' ? Math.min(sel.i, kfs.length - 2) : -1;

  /* ---- preview: apply the camera to the player element (identity = untouched) ---- */
  useEffect(() => {
    const el = video.current;
    if (!el) return;
    if (isIdentity(kfs)) {
      el.style.transform = '';
      return;
    }
    let raf = 0;
    const tick = () => {
      const rect = el.getBoundingClientRect();
      const cam = cameraAt(kfs, eases, el.currentTime);
      el.style.transform = previewTransform(cam, rect, el.videoWidth, el.videoHeight, 0.92);
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => {
      cancelAnimationFrame(raf);
      el.style.transform = '';
    };
  }, [kfs, eases, video]);

  /* ---- playhead while the panel is open ---- */
  useEffect(() => {
    if (!open) return;
    let raf = 0;
    let last = -1;
    const tick = () => {
      const t = video.current?.currentTime ?? 0;
      if (Math.abs(t - last) > 0.016) {
        setPlayhead(t);
        last = t;
      }
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => cancelAnimationFrame(raf);
  }, [open, video]);

  /* ---- close on Escape / outside click (captures before the player's own keys) ---- */
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.stopPropagation();
        setOpen(false);
      }
    };
    const onDown = (event: PointerEvent) => {
      const target = event.target as Element | null;
      if (target && !target.closest('[data-menu="camera"]')) setOpen(false);
    };
    document.addEventListener('keydown', onKey, true);
    document.addEventListener('pointerdown', onDown);
    return () => {
      document.removeEventListener('keydown', onKey, true);
      document.removeEventListener('pointerdown', onDown);
    };
  }, [open]);

  /* ---- keyframe / segment operations (kfs.length = eases.length + 1) ---- */

  const insertKf = useCallback(
    (t: number): string | null => {
      const result = insertKeyframe(kfs, eases, t, uid());
      if (!result) return null;
      setKfs(result.kfs);
      setEases(result.eases);
      return result.kf.id;
    },
    [kfs, eases],
  );

  const removeKf = useCallback(
    (id: string) => {
      const result = removeKeyframe(kfs, eases, id);
      if (!result) return;
      setKfs(result.kfs);
      setEases(result.eases);
      setSel({ kind: 'seg', i: Math.max(0, Math.min(result.index - 1, result.kfs.length - 2)) });
    },
    [kfs, eases],
  );

  const moveKf = useCallback(
    (id: string, t: number) => {
      const i = kfs.findIndex((k) => k.id === id);
      if (i === -1) return;
      const lo = i > 0 ? kfs[i - 1].t + 0.12 : 0;
      const hi = i < kfs.length - 1 ? kfs[i + 1].t - 0.12 : CLIP_DURATION;
      const time = Math.max(lo, Math.min(hi, t));
      const next = kfs.map((k) => (k.id === id ? { ...k, t: time } : k));
      next.sort((a, b) => a.t - b.t);
      setKfs(next);
    },
    [kfs],
  );

  const updateKf = useCallback(
    (id: string, patch: Partial<Pick<Keyframe, 'cx' | 'cy' | 'z'>>) => {
      setKfs((list) =>
        list.map((k) => {
          if (k.id !== id) return k;
          const merged = { ...k, ...patch };
          const half = 1 / (2 * Math.max(1, merged.z));
          merged.cx = Math.max(half, Math.min(1 - half, merged.cx));
          merged.cy = Math.max(half, Math.min(1 - half, merged.cy));
          merged.z = Math.max(1, Math.min(3, merged.z));
          return merged;
        }),
      );
    },
    [],
  );

  function addKeyframe() {
    let t: number;
    if (sel.kind === 'seg') {
      const i = Math.max(0, Math.min(sel.i, kfs.length - 2));
      t = (kfs[i].t + kfs[i + 1].t) / 2;
    } else {
      const i = kfs.findIndex((k) => k.id === sel.id);
      if (i === -1) return;
      const j = i < kfs.length - 1 ? i + 1 : i - 1;
      t = (kfs[i].t + kfs[j].t) / 2;
    }
    const id = insertKf(t);
    if (id) setSel({ kind: 'kf', id });
  }

  function resetCamera() {
    setKfs(defaultKeyframes());
    setEases(defaultSegments());
    setSel({ kind: 'seg', i: 0 });
    setStatus('Camera reset — original framing');
  }

  /* ---- timeline interactions ---- */

  function timeFromEvent(event: ReactPointerEvent<HTMLDivElement>) {
    const rect = event.currentTarget.getBoundingClientRect();
    return Math.max(0, Math.min(CLIP_DURATION, ((event.clientX - rect.left) / rect.width) * CLIP_DURATION));
  }

  function onTimelineDouble(event: ReactPointerEvent<HTMLDivElement>) {
    const target = event.target as Element;
    if (target.closest('.cam-kf')) return;
    const id = insertKf(timeFromEvent(event));
    if (id) setSel({ kind: 'kf', id });
  }

  function onKfDown(event: ReactPointerEvent<HTMLSpanElement>, id: string) {
    event.stopPropagation();
    const rect = event.currentTarget.parentElement?.getBoundingClientRect();
    if (!rect) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    const grabT = ((event.clientX - rect.left) / rect.width) * CLIP_DURATION;
    dragRef.current = { id, grabT, rectW: rect.width, moved: false };
    setSel({ kind: 'kf', id });
  }

  function onKfMove(event: ReactPointerEvent<HTMLSpanElement>) {
    const drag = dragRef.current;
    if (!drag) return;
    const rect = event.currentTarget.parentElement?.getBoundingClientRect();
    if (!rect) return;
    const now = ((event.clientX - rect.left) / rect.width) * CLIP_DURATION;
    if ((Math.abs(now - drag.grabT) / CLIP_DURATION) * rect.width > 4) drag.moved = true;
    if (drag.moved) moveKf(drag.id, now);
  }

  function onKfUp(event: ReactPointerEvent<HTMLSpanElement>) {
    const drag = dragRef.current;
    dragRef.current = null;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    if (drag) setSel({ kind: 'kf', id: drag.id });
  }

  /* ---- render: original speed, camera baked in ---- */

  async function renderCamera() {
    const v = video.current;
    if (!v || busyRef.current) return;
    const backup = { loop: v.loop, rate: v.playbackRate, time: v.currentTime, paused: v.paused };
    busyRef.current = true;
    setStatus('');
    setRendering(0);
    try {
      const w = v.videoWidth;
      const h = v.videoHeight;
      if (!w || !h) throw new Error('Video not ready yet');
      const type = mime.current;
      if (!type) throw new Error('Recording is not supported in this browser');
      const canvas = document.createElement('canvas');
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext('2d');
      if (!ctx) throw new Error('Canvas unavailable');
      const stream = canvas.captureStream(24);
      const recorder = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 15_000_000 });
      const chunks: Blob[] = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunks.push(event.data);
      };
      const stopped = new Promise<void>((resolve, reject) => {
        recorder.onstop = () => resolve();
        recorder.onerror = () => reject(new Error('Recorder failed'));
      });

      v.pause();
      v.loop = false;
      v.playbackRate = 1; // original fastness — always
      await seekTo(v, 0);
      recorder.start(200);
      await v.play();

      const hasRvfc = typeof (v as HTMLVideoElement & {
        requestVideoFrameCallback?: (cb: () => void) => number;
        cancelVideoFrameCallback?: (h: number) => void;
      }).requestVideoFrameCallback === 'function';

      await new Promise<void>((resolve) => {
        const draw = () => {
          const cam = cameraAt(kfs, eases, v.currentTime);
          drawFrame(ctx, v, cam, w, h);
          setRendering(Math.min(1, v.currentTime / CLIP_DURATION));
          if (v.ended || v.currentTime >= CLIP_DURATION - 0.015) {
            const final = cameraAt(kfs, eases, CLIP_DURATION);
            drawFrame(ctx, v, final, w, h);
            resolve();
            return;
          }
          schedule();
        };
        const schedule = () => {
          if (hasRvfc) {
            (v as HTMLVideoElement & { requestVideoFrameCallback: (cb: () => void) => number }).requestVideoFrameCallback(draw);
          } else {
            requestAnimationFrame(draw);
          }
        };
        schedule();
        window.setTimeout(() => resolve(), (CLIP_DURATION + 5) * 1000); // safety net
      });

      recorder.stop();
      await stopped;
      const ext = type.includes('mp4') ? 'mp4' : 'webm';
      const blob = new Blob(chunks, { type: type.split(';')[0] });
      if (!blob.size) throw new Error('Recording came out empty');
      saveBlob(blob, `gargantua-camera.${ext}`);
      setStatus(`Saved gargantua-camera.${ext} · 5s · original speed`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Render failed');
    } finally {
      busyRef.current = false;
      setRendering(null);
      v.pause();
      v.loop = backup.loop;
      v.playbackRate = backup.rate;
      await seekTo(v, backup.time);
      if (!backup.paused) void v.play().catch(() => {});
    }
  }

  const renderLabel = rendering !== null ? `${Math.round(rendering * 100)}%` : mime.current?.includes('mp4') ? 'Render MP4' : 'Render WebM';

  /* ---- UI ---- */

  return (
    <div className="relative" data-menu="camera">
      <button
        type="button"
        className="action glass cam-trigger"
        aria-expanded={open}
        aria-label="Camera keyframes"
        title="Camera keyframes"
        onClick={() => setOpen(!open)}
      >
        <Camera size={17} />
        <span>Camera</span>
        <ChevronDown size={15} />
      </button>

      {open && (
        <div
          className="popup cam-panel"
          role="dialog"
          aria-label="Camera keyframes"
          onKeyDown={(event) => {
            if (event.key === ' ' && !(event.target as Element).closest('button')) {
              event.preventDefault();
              event.stopPropagation();
            }
            if ((event.key === 'ArrowLeft' || event.key === 'ArrowRight') && !(event.target as Element).matches('input')) {
              event.stopPropagation();
            }
          }}
        >
          <div className="cam-head">
            <div>
              <div className="cam-title">Camera keyframes</div>
              <div className="cam-hint">Placement only — rotation &amp; speed stay original</div>
            </div>
            <button type="button" className="cam-close" aria-label="Close camera panel" onClick={() => setOpen(false)}>
              <X size={18} />
            </button>
          </div>

          {/* timeline: segments are bands, diamonds are keyframes */}
          <div
            className="cam-timeline"
            onDoubleClick={onTimelineDouble}
            style={{ '--ph': `${(playhead / CLIP_DURATION) * 100}%` } as CSSProperties}
          >
            {kfs.slice(0, -1).map((k, i) => (
              <button
                type="button"
                key={`seg-${k.id}`}
                className={`cam-seg${sel.kind === 'seg' && sel.i === i ? ' on' : ''}`}
                style={{
                  left: `${(k.t / CLIP_DURATION) * 100}%`,
                  width: `${((kfs[i + 1].t - k.t) / CLIP_DURATION) * 100}%`,
                }}
                title={`Segment ${i + 1}: ${k.t.toFixed(2)}s → ${kfs[i + 1].t.toFixed(2)}s`}
                onClick={() => setSel({ kind: 'seg', i })}
              >
                <span>{i + 1}</span>
              </button>
            ))}
            {kfs.map((k) => (
              <span
                key={k.id}
                className={`cam-kf${sel.kind === 'kf' && sel.id === k.id ? ' on' : ''}`}
                style={{ left: `${(k.t / CLIP_DURATION) * 100}%` }}
                title={`${k.t.toFixed(2)}s`}
                onPointerDown={(event) => onKfDown(event, k.id)}
                onPointerMove={onKfMove}
                onPointerUp={onKfUp}
                onPointerCancel={onKfUp}
              />
            ))}
            <span className="cam-playhead" />
          </div>

          {sel.kind === 'seg' && selSeg >= 0 && (
            <>
              <div className="cam-sel-title">
                Segment {selSeg + 1} · {kfs[selSeg].t.toFixed(2)}s → {kfs[selSeg + 1].t.toFixed(2)}s — easing graph for this area
              </div>
              <div className="cam-presets">
                {PRESETS.map((preset) => (
                  <button
                    type="button"
                    key={preset.name}
                    className={`cam-preset${sameBezier(eases[selSeg], preset.bez) ? ' on' : ''}`}
                    onClick={() => setEases(eases.map((e, i) => (i === selSeg ? preset.bez : e)))}
                  >
                    {preset.name}
                  </button>
                ))}
              </div>
              <CurveEditor
                value={eases[selSeg]}
                onChange={(next) => setEases(eases.map((e, i) => (i === selSeg ? next : e)))}
                label={`segment ${selSeg + 1} · ${kfs[selSeg].t.toFixed(2)}s → ${kfs[selSeg + 1].t.toFixed(2)}s`}
              />
            </>
          )}

          {selKf && (
            <>
              <div className="cam-sel-title">Keyframe · {selKf.t.toFixed(2)}s — camera placement</div>
              <div className="cam-sliders">
                <label className="cam-slider-row">
                  <span>Zoom</span>
                  <input
                    type="range"
                    className="cam-range"
                    min={1}
                    max={3}
                    step={0.01}
                    value={selKf.z}
                    onChange={(event) => updateKf(selKf.id, { z: Number(event.target.value) })}
                  />
                  <output>{selKf.z.toFixed(2)}×</output>
                </label>
                <label className="cam-slider-row">
                  <span>Center X</span>
                  <input
                    type="range"
                    className="cam-range"
                    min={1 / (2 * selKf.z)}
                    max={1 - 1 / (2 * selKf.z)}
                    step={0.001}
                    value={selKf.cx}
                    disabled={selKf.z <= 1.001}
                    onChange={(event) => updateKf(selKf.id, { cx: Number(event.target.value) })}
                  />
                  <output>{(selKf.cx * 100).toFixed(0)}%</output>
                </label>
                <label className="cam-slider-row">
                  <span>Center Y</span>
                  <input
                    type="range"
                    className="cam-range"
                    min={1 / (2 * selKf.z)}
                    max={1 - 1 / (2 * selKf.z)}
                    step={0.001}
                    value={selKf.cy}
                    disabled={selKf.z <= 1.001}
                    onChange={(event) => updateKf(selKf.id, { cy: Number(event.target.value) })}
                  />
                  <output>{(selKf.cy * 100).toFixed(0)}%</output>
                </label>
              </div>
              <div className="cam-sub-hint">{selKf.z <= 1.001 ? 'Zoom in to pan the camera' : 'Pan is clamped to stay inside the frame'}</div>
            </>
          )}

          <div className="cam-actions">
            <button type="button" className="cam-btn" onClick={addKeyframe} title="Add a keyframe inside the selected segment">
              <Plus size={15} /> Keyframe
            </button>
            <button
              type="button"
              className="cam-btn"
              onClick={() => sel.kind === 'kf' && removeKf(sel.id)}
              disabled={sel.kind !== 'kf' || kfs.length <= 2}
              title="Delete selected keyframe"
            >
              <Trash2 size={15} /> Delete
            </button>
            <button type="button" className="cam-btn" onClick={resetCamera} title="Back to the original framing">
              Reset
            </button>
            <button
              type="button"
              className="cam-render"
              onClick={renderCamera}
              disabled={rendering !== null}
              title="Bake the camera move at the original 5s speed"
            >
              <Download size={15} />
              <span>{renderLabel}</span>
              {rendering !== null && <i className="cam-progress" style={{ width: `${rendering * 100}%` }} />}
            </button>
          </div>

          <div className="cam-status" role="status">
            {status || 'Double-click the timeline to drop a keyframe · drag diamonds to retime'}
          </div>
        </div>
      )}
    </div>
  );
}
