/* Black hole WebGL renderer + camera choreography for the reel.
 *
 * Shaders are the verbatim, glslang-validated port from ../index.html.
 * Camera keys travel with the same easing graphs as the studio app —
 * each key names the curve used to reach it (expo snap, in-out whip, ...).
 */
import { VERT, FRAG } from './shaders';
import { cubicBezier, EASE_PRESETS } from './easing-core';

export type Cam = {
  az: number; el: number; dist: number; fov: number; roll: number; cx: number; cy: number;
};

type Key = { t: number; cam: Cam; ease: string };

/* Choreography over the full 20 s. dist is in "M" (the studio's unit). */
const KEYS: Key[] = [
  { t: 0,     cam: { az: -35, el: -20, dist: 620, fov: 50, roll: -6,  cx: 0.5,  cy: 0.5  }, ease: 'linear' },
  { t: 4,     cam: { az:  25, el: -35, dist: 300, fov: 54, roll: -14, cx: 0.5,  cy: 0.5  }, ease: 'expo'   }, // snap in
  { t: 8,     cam: { az: 125, el:  -7, dist: 130, fov: 58, roll:  -3, cx: 0.5,  cy: 0.5  }, ease: 'inout'  }, // whip across
  { t: 11.5,  cam: { az: 215, el:   4, dist: 175, fov: 60, roll:   6, cx: 0.5,  cy: 0.52 }, ease: 'out'    }, // ease to edge-on
  { t: 15,    cam: { az: 300, el: -45, dist: 280, fov: 54, roll: -12, cx: 0.5,  cy: 0.5  }, ease: 'inout'  }, // swing over the top
  { t: 20,    cam: { az: 353, el: -24, dist: 520, fov: 50, roll:  -6, cx: 0.5,  cy: 0.48 }, ease: 'out'    }, // settle wide
];

const LOOK = {
  arc: 1.35, whiten: 0.85, haze: 0.07, lens: 1, thick: 1, dust: 1,
  bright: 1, photon: 1, glow: 0.12, exposure: 1.15, rot: 1, stars: 1,
};

/* ---- easing graphs (cubic-bezier presets from the studio) ---- */
const BEZ: Record<string, [number, number, number, number]> = {};
for (const p of EASE_PRESETS) {
  BEZ[p.id] = (p.bez && p.bez.length === 4
    ? p.bez as [number, number, number, number]
    : [0, 0, 1, 1]);
}
const easeCache = new Map<string, (u: number) => number>();
function easeAt(id: string, u: number): number {
  let f = easeCache.get(id);
  if (!f) {
    const b = BEZ[id] ?? [0.42, 0, 0.58, 1];
    f = cubicBezier(b[0], b[1], b[2], b[3]);
    easeCache.set(id, f);
  }
  return f(u);
}

export function camAt(time: number): Cam {
  if (time <= KEYS[0].t) return { ...KEYS[0].cam };
  const last = KEYS[KEYS.length - 1];
  if (time >= last.t) return { ...last.cam };
  let i = 0;
  while (i < KEYS.length - 2 && KEYS[i + 1].t <= time) i++;
  const a = KEYS[i], b = KEYS[i + 1];
  const u = easeAt(b.ease, (time - a.t) / (b.t - a.t));
  const out = { ...a.cam } as Cam;
  (Object.keys(a.cam) as (keyof Cam)[]).forEach((k) => {
    out[k] = a.cam[k] + (b.cam[k] - a.cam[k]) * u;
  });
  return out;
}

/* ---- WebGL plumbing ---- */
export type GLState = {
  gl: WebGL2RenderingContext;
  U: Record<string, WebGLUniformLocation | null>;
};

const UNIFORM_NAMES = [
  'uRes', 'uTime', 'uAz', 'uEl', 'uDist', 'uFov', 'uRoll', 'uCx', 'uCy',
  'uArc', 'uWhiten', 'uHaze', 'uLens', 'uThick', 'uDust', 'uBright',
  'uPhoton', 'uGlow', 'uExposure', 'uRot', 'uStars', 'uSteps', 'uOct', 'uScale',
] as const;

export function initGL(canvas: HTMLCanvasElement): GLState | null {
  const gl = canvas.getContext('webgl2', {
    antialias: false,
    alpha: false,
    depth: false,
    stencil: false,
    // preserveDrawingBuffer: the renderer screenshots the canvas from outside;
    // without this the buffer may be cleared before the capture.
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  });
  if (!gl) {
    // eslint-disable-next-line no-console
    console.error('[reel] WebGL2 unavailable');
    return null;
  }
  const sh = (type: number, src: string): WebGLShader | null => {
    const s = gl.createShader(type);
    if (!s) return null;
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      // eslint-disable-next-line no-console
      console.error('[reel] shader error:', gl.getShaderInfoLog(s));
      return null;
    }
    return s;
  };
  const vs = sh(gl.VERTEX_SHADER, VERT);
  const fs = sh(gl.FRAGMENT_SHADER, FRAG);
  if (!vs || !fs) return null;
  const prog = gl.createProgram();
  if (!prog) return null;
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    // eslint-disable-next-line no-console
    console.error('[reel] link error:', gl.getProgramInfoLog(prog));
    return null;
  }
  gl.useProgram(prog);
  const U: Record<string, WebGLUniformLocation | null> = {};
  for (const n of UNIFORM_NAMES) U[n] = gl.getUniformLocation(prog, n);
  return { gl, U };
}

export function drawFrame(s: GLState, w: number, h: number, timeSec: number, steps: number): void {
  const { gl, U } = s;
  const cam = camAt(timeSec);
  gl.viewport(0, 0, w, h);
  gl.uniform2f(U.uRes!, w, h);
  gl.uniform1f(U.uTime!, timeSec);
  gl.uniform1f(U.uAz!, cam.az);
  gl.uniform1f(U.uEl!, cam.el);
  gl.uniform1f(U.uDist!, cam.dist * 0.1);
  gl.uniform1f(U.uFov!, cam.fov);
  gl.uniform1f(U.uRoll!, cam.roll);
  gl.uniform1f(U.uCx!, cam.cx);
  gl.uniform1f(U.uCy!, cam.cy);
  gl.uniform1f(U.uArc!, LOOK.arc);
  gl.uniform1f(U.uWhiten!, LOOK.whiten);
  gl.uniform1f(U.uHaze!, LOOK.haze);
  gl.uniform1f(U.uLens!, LOOK.lens);
  gl.uniform1f(U.uThick!, LOOK.thick);
  gl.uniform1f(U.uDust!, LOOK.dust);
  gl.uniform1f(U.uBright!, LOOK.bright);
  gl.uniform1f(U.uPhoton!, LOOK.photon);
  gl.uniform1f(U.uGlow!, LOOK.glow);
  gl.uniform1f(U.uExposure!, LOOK.exposure);
  gl.uniform1f(U.uRot!, LOOK.rot);
  gl.uniform1f(U.uStars!, LOOK.stars);
  gl.uniform1i(U.uSteps!, steps);
  gl.uniform1i(U.uOct!, 4);
  gl.uniform1f(U.uScale!, 0.9);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}
