/* Verbatim port of the unit-tested easing-curve module from index.html. */

/* Pure easing-curve module: cubic-bezier presets + Catmull-Rom custom graphs. */
function cubicBezier(x1, y1, x2, y2){
  const A = (a, b) => 1 - 3 * b + 3 * a;
  const B = (a, b) => 3 * b - 6 * a;
  const C = a => 3 * a;
  const calc = (t, a, b) => ((A(a, b) * t + B(a, b)) * t + C(a)) * t;
  const slope = (t, a, b) => 3 * A(a, b) * t * t + 2 * B(a, b) * t + C(a);
  return function(x){
    if(x <= 0) return 0;
    if(x >= 1) return 1;
    let t = x;
    for(let i = 0; i < 8; i++){
      const xs = calc(t, x1, x2) - x;
      if(Math.abs(xs) < 1e-6) break;
      const d = slope(t, x1, x2);
      if(Math.abs(d) < 1e-6) break;
      t -= xs / d;
    }
    if(Math.abs(calc(t, x1, x2) - x) > 1e-4){          // bisection fallback
      let lo = 0, hi = 1;
      for(let i = 0; i < 24; i++){
        t = (lo + hi) / 2;
        if(calc(t, x1, x2) < x) lo = t; else hi = t;
      }
    }
    return calc(t, y1, y2);
  };
}
function bezierPoints(bez){
  const f = cubicBezier(bez[0], bez[1], bez[2], bez[3]);
  return [0, 0.2, 0.4, 0.6, 0.8, 1].map(x => ({ x, y: f(x) }));
}
/* Catmull-Rom through control points -> dense uniform-x samples (N values, x = i/(N-1)). */
function sampleCurve(points, N){
  N = N || 257;
  const n = points.length;
  const out = new Array(N);
  if(n < 2){
    const y = n ? points[0].y : 0;
    for(let i = 0; i < N; i++) out[i] = y;
    return out;
  }
  if(n === 2){
    for(let i = 0; i < N; i++){
      const u = i / (N - 1);
      out[i] = points[0].y + (points[1].y - points[0].y) * u;
    }
    return out;
  }
  const px = [], py = [];
  const per = Math.max(16, Math.ceil(N / (n - 1)) * 4);
  for(let s = 0; s < n - 1; s++){
    const p0 = points[Math.max(0, s - 1)], p1 = points[s],
          p2 = points[s + 1], p3 = points[Math.min(n - 1, s + 2)];
    for(let j = 0; j <= per; j++){
      if(s > 0 && j === 0) continue;
      const t = j / per, t2 = t * t, t3 = t2 * t;
      px.push(0.5 * ((2 * p1.x) + (-p0.x + p2.x) * t +
        (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 +
        (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3));
      py.push(0.5 * ((2 * p1.y) + (-p0.y + p2.y) * t +
        (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 +
        (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3));
    }
  }
  let k = 0;
  for(let i = 0; i < N; i++){
    const u = i / (N - 1);
    if(u <= px[0]){ out[i] = py[0]; continue; }
    if(u >= px[px.length - 1]){ out[i] = py[py.length - 1]; continue; }
    while(k < px.length - 2 && px[k + 1] < u) k++;
    const x0 = px[k], x1 = px[k + 1];
    const f = x1 > x0 ? Math.max(0, Math.min(1, (u - x0) / (x1 - x0))) : 0;
    out[i] = py[k] + (py[k + 1] - py[k]) * f;
  }
  out[0] = points[0].y;
  out[N - 1] = points[n - 1].y;
  return out;
}
const EASE_PRESETS = [
  { id:'linear', name:'Linear',      pts:[{ x:0, y:0 }, { x:1, y:1 }] },
  { id:'in',     name:'Ease in',     bez:[0.42, 0, 1, 1] },
  { id:'out',    name:'Ease out',    bez:[0, 0, 0.58, 1] },
  { id:'inout',  name:'Ease-in-out', bez:[0.42, 0, 0.58, 1] },
  { id:'expo',   name:'Snap out',    bez:[0.19, 1, 0.22, 1] },
  { id:'back',   name:'Overshoot',   bez:[0.34, 1.56, 0.64, 1] },
];
function presetPoints(preset){
  return (preset.pts ? preset.pts : bezierPoints(preset.bez)).map(p => ({ x: p.x, y: p.y }));
}


export { cubicBezier, bezierPoints, sampleCurve, EASE_PRESETS, presetPoints };
