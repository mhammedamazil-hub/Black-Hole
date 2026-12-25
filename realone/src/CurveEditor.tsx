import { useCallback, useEffect, useRef } from 'react';
import type { PointerEvent as ReactPointerEvent } from 'react';
import { cubicBezier } from './easing-core';
import type { Bezier } from './camera';

type Props = {
  value: Bezier;
  onChange: (next: Bezier) => void;
  /** e.g. "Segment 1 · 0.0s → 2.5s" — drawn as the graph caption. */
  label: string;
};

const PAD = { l: 46, r: 16, t: 14, b: 28 };
const Y_MIN = -0.5;
const Y_MAX = 1.5;

/**
 * Easing graph for ONE keyframe segment: x is progress inside this segment
 * only (0 → 1), so each segment in the timeline gets its own curve.
 */
export default function CurveEditor({ value, onChange, label }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drag = useRef<0 | 1 | null>(null);

  const plot = useCallback((w: number, h: number) => {
    const iw = w - PAD.l - PAD.r;
    const ih = h - PAD.t - PAD.b;
    return {
      x: (u: number) => PAD.l + u * iw,
      y: (v: number) => PAD.t + (1 - (v - Y_MIN) / (Y_MAX - Y_MIN)) * ih,
      ix: (px: number) => (px - PAD.l) / iw,
      iy: (py: number) => Y_MIN + (1 - (py - PAD.t) / ih) * (Y_MAX - Y_MIN),
      iw,
      ih,
    };
  }, []);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
      canvas.width = w * dpr;
      canvas.height = h * dpr;
    }
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const p = plot(w, h);

    // grid
    ctx.lineWidth = 1;
    for (const gx of [0, 0.25, 0.5, 0.75, 1]) {
      ctx.strokeStyle = gx === 0 || gx === 1 ? 'rgba(255,248,239,0.28)' : 'rgba(255,248,239,0.09)';
      ctx.beginPath();
      ctx.moveTo(p.x(gx), p.y(Y_MIN));
      ctx.lineTo(p.x(gx), p.y(Y_MAX));
      ctx.stroke();
    }
    for (const gy of [Y_MIN, 0, 0.5, 1, Y_MAX]) {
      ctx.strokeStyle = gy === 0 || gy === 1 ? 'rgba(255,248,239,0.32)' : 'rgba(255,248,239,0.09)';
      ctx.beginPath();
      ctx.moveTo(p.x(0), p.y(gy));
      ctx.lineTo(p.x(1), p.y(gy));
      ctx.stroke();
    }

    // axis labels
    ctx.fillStyle = 'rgba(255,248,239,0.55)';
    ctx.font = '10px "IBM Plex Mono", monospace';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    for (const gy of [1, 0, -0.5]) ctx.fillText(gy.toFixed(gy === 0 ? 0 : 1), PAD.l - 7, p.y(gy));
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    for (const gx of [0, 0.5, 1]) ctx.fillText(gx.toFixed(gx === 0 || gx === 1 ? 0 : 1), p.x(gx), h - PAD.b + 8);

    // reference diagonal
    ctx.strokeStyle = 'rgba(255,248,239,0.16)';
    ctx.setLineDash([4, 5]);
    ctx.beginPath();
    ctx.moveTo(p.x(0), p.y(0));
    ctx.lineTo(p.x(1), p.y(1));
    ctx.stroke();
    ctx.setLineDash([]);

    // curve
    const f = cubicBezier(value[0], value[1], value[2], value[3]);
    ctx.strokeStyle = '#ffd7a9';
    ctx.lineWidth = 2.5;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    for (let i = 0; i <= 64; i++) {
      const u = i / 64;
      const px = p.x(u);
      const py = p.y(f(u));
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();

    // handles
    const h1 = { x: p.x(value[0]), y: p.y(value[1]) };
    const h2 = { x: p.x(value[2]), y: p.y(value[3]) };
    ctx.strokeStyle = 'rgba(255,215,169,0.65)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(p.x(0), p.y(0));
    ctx.lineTo(h1.x, h1.y);
    ctx.moveTo(p.x(1), p.y(1));
    ctx.lineTo(h2.x, h2.y);
    ctx.stroke();
    for (const [i, pt] of [[0, h1], [1, h2]] as const) {
      const active = drag.current === i;
      ctx.fillStyle = active ? '#fff8ef' : '#ffd7a9';
      ctx.strokeStyle = 'rgba(3,5,9,0.85)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, active ? 8.5 : 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
  }, [value, plot, drag]);

  useEffect(() => {
    draw();
  }, [draw]);

  useEffect(() => {
    const onResize = () => draw();
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, [draw]);

  function pointerPos(event: ReactPointerEvent<HTMLCanvasElement>) {
    const rect = event.currentTarget.getBoundingClientRect();
    return { x: event.clientX - rect.left, y: event.clientY - rect.top, w: rect.width, h: rect.height };
  }

  function onPointerDown(event: ReactPointerEvent<HTMLCanvasElement>) {
    const { x, y, w, h } = pointerPos(event);
    const p = plot(w, h);
    const d1 = Math.hypot(x - p.x(value[0]), y - p.y(value[1]));
    const d2 = Math.hypot(x - p.x(value[2]), y - p.y(value[3]));
    const pick = Math.min(d1, d2) < 18 ? (d1 <= d2 ? 0 : 1) : null;
    if (pick === null) return;
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = pick;
    draw();
  }

  function onPointerMove(event: ReactPointerEvent<HTMLCanvasElement>) {
    if (drag.current === null) return;
    const { x, y, w, h } = pointerPos(event);
    const p = plot(w, h);
    const nx = Math.max(0, Math.min(1, p.ix(x)));
    const ny = Math.max(Y_MIN, Math.min(Y_MAX, p.iy(y)));
    const next = [...value] as Bezier;
    if (drag.current === 0) {
      next[0] = nx;
      next[1] = ny;
    } else {
      next[2] = nx;
      next[3] = ny;
    }
    onChange(next);
  }

  function endDrag(event: ReactPointerEvent<HTMLCanvasElement>) {
    if (drag.current === null) return;
    drag.current = null;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    draw();
  }

  return (
    <div className="curve-editor">
      <div className="curve-caption">{label}</div>
      <canvas
        ref={canvasRef}
        className="curve-canvas"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
      />
      <div className="curve-values" aria-hidden="true">
        {value.map((v) => v.toFixed(2)).join('  ')}
      </div>
    </div>
  );
}
