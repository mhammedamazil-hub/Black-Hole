/* Verbatim port of the validated WebGL2 shaders from index.html (glslang-tested). */
export const VERT = `#version 300 es
void main(){
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

export const FRAG = `#version 300 es
precision highp float;
out vec4 O;
uniform vec2  uRes;
uniform float uTime;
uniform float uAz,uEl,uDist,uFov,uRoll,uCx,uCy;
uniform float uArc,uWhiten,uHaze,uLens,uThick,uDust,uBright,uPhoton,uGlow,uExposure,uRot,uStars;
uniform int   uSteps,uOct;
uniform float uScale;

float h12(vec2 p){
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}
float vn(vec2 p){
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = h12(i);
  float b = h12(i + vec2(1.0, 0.0));
  float c = h12(i + vec2(0.0, 1.0));
  float d = h12(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float fbm(vec2 p){
  float v = 0.0, a = 0.5, n = 0.0;
  for(int i = 0; i < 4; i++){
    if(i >= uOct) break;
    v += a * vn(p); n += a;
    p = p * 2.03 + vec2(17.3, 9.1);
    a *= 0.5;
  }
  return v / max(n, 0.0001);
}

vec3 starField(vec3 d){
  vec2 suv = vec2(atan(d.z, d.x), asin(clamp(d.y, -1.0, 1.0)));
  vec2 g = suv * vec2(42.0, 27.0);
  vec2 id = floor(g), f = fract(g);
  float m = h12(id);
  vec3 c = vec3(0.0);
  if(m > 0.9865){
    vec2 sp = vec2(h12(id + vec2(7.1, 3.3)), h12(id + vec2(1.7, 9.2)));
    float dd = length((f - sp) * vec2(1.0, 1.4));
    float b = (m - 0.9865) / 0.0135;
    c = vec3(0.78, 0.84, 1.0) * b * b * exp(-dd * dd * 240.0) * 1.5;
  }
  float neb = fbm(suv * vec2(6.0, 4.0) + 2.7);
  c += vec3(0.10, 0.13, 0.24) * neb * neb * 0.4;
  return c;
}

vec3 diskShade(vec3 pm, float rm, vec3 toCam){
  float R_OUT = clamp(12.5 * (uArc / 1.35), 6.0, 20.0);
  float t = clamp((rm - 3.1) / max(R_OUT - 3.1, 0.5), 0.0, 1.0);

  float ang = atan(pm.z, pm.x);
  // integer-multiple spiral phase: identical after ang += 2*PI -> no seam line
  float th = (ang + 3.0 * sqrt(max(rm, 0.001)) / 4.0) * 3.0;
  vec2 cir = vec2(cos(th), sin(th));
  float omega = 6.0 * pow(max(rm, 1.0), -1.5) * uRot;              // keplerian-ish
  float rotT = uTime * omega * 3.0;                                 // differential swirl
  vec2 cirR = vec2(cir.x * cos(rotT) - cir.y * sin(rotT),
                   cir.x * sin(rotT) + cir.y * cos(rotT));
  vec2 np = cirR * 2.1 + vec2(rm * 1.7, rm * 0.55);
  float n1 = fbm(np);
  float n2 = fbm(cirR * vec2(3.3, 1.15) + vec2(4.2, 8.8) + vec2(rm * 0.6, rm * 2.4));
  float band = pow(clamp(0.05 + 0.95 * n1 * (0.55 + 0.75 * n2), 0.0, 1.0), 2.0);

  vec3 hot  = vec3(1.00, 0.97, 0.93);
  vec3 gold = vec3(1.00, 0.54, 0.29);                              // golden red (skill)
  vec3 deep = vec3(0.78, 0.17, 0.05);
  vec3 c = mix(hot, gold, smoothstep(0.0, 0.30, t));
  c = mix(c, deep, smoothstep(0.40, 1.0, t));

  vec3 tang = normalize(vec3(-pm.z, 0.0, pm.x));
  float app = dot(tang, toCam);
  float ap = max(app, 0.0);
  float boost = 1.0 + 2.4 * uWhiten * ap * ap + 0.6 * uWhiten * ap;
  c = mix(c, vec3(1.0, 0.985, 0.96), clamp(uWhiten * ap * 0.8, 0.0, 0.9));
  boost *= 1.0 - 0.45 * uWhiten * max(-app, 0.0);

  float rim = exp(-pow((rm - 3.35) / 0.5, 2.0));
  return c * band * boost + vec3(1.0, 0.9, 0.8) * rim * 0.6 * boost;
}

void main(){
  vec2 uv = (gl_FragCoord.xy * 2.0 - uRes) / uRes.y;

  float el = radians(uEl), az = radians(uAz);
  vec3 pos = uDist * vec3(cos(el) * cos(az), sin(el), cos(el) * sin(az));
  vec3 fwd = normalize(-pos);
  vec3 right = normalize(cross(fwd, vec3(0.0, 1.0, 0.0)));
  vec3 up = cross(right, fwd);
  float cr = cos(radians(uRoll)), sr = sin(radians(uRoll));
  vec3 rgt = right * cr + up * sr;
  vec3 upt = up * cr - right * sr;

  vec2 holeP = vec2(uCx * 2.0 - 1.0, 1.0 - uCy * 2.0);
  vec2 uvs = uv - holeP;
  float focal = 1.0 / tan(radians(uFov) * 0.5);
  vec3 rd = normalize(fwd * focal + rgt * uvs.x + upt * uvs.y);

  vec3 ro = pos;
  vec3 p = ro, v = rd;
  vec3 hv = cross(p, v);
  float h2 = dot(hv, hv);
  vec3 col = vec3(0.0);
  float tr = 1.0, minR = 1e9, path = 0.0;
  bool cap = false;
  float R_OUT = clamp(12.5 * (uArc / 1.35), 6.0, 20.0);

  for(int i = 0; i < 512; i++){
    if(i >= uSteps) break;
    float r = length(p);
    minR = min(minR, r);
    if(r < 1.0){ cap = true; break; }                 // horizon (r_s = 1)
    if(path > 170.0) break;
    if(r > 55.0 && dot(p, v) > 0.0 && path > 5.0) break;

    float dt = clamp(0.16 * (r - 0.72), 0.045, 1.5) * uScale;
    dt = min(dt, 0.07 + 0.30 * abs(p.y));             // refine near the disk plane

    vec3 a = -1.5 * uLens * h2 * p / pow(r, 5.0);     // null-geodesic bending (M=0.5 units)
    v += a * dt;
    vec3 pn = p + v * dt;

    vec3 pm = 0.5 * (p + pn);
    float rm = length(pm.xz);
    float mask = smoothstep(3.0, 3.6, rm) * (1.0 - smoothstep(R_OUT - 2.5, R_OUT, rm));
    if(mask > 0.001){
      float H = max(0.035 * uThick, uThick * (0.045 + 0.05 * rm));
      float vert = exp(-(pm.y * pm.y) / (H * H));
      float dens = vert * mask;
      if(dens > 0.003){
        vec3 toCam = normalize(ro - pm);
        vec3 em = diskShade(pm, rm, toCam) * uBright * 4.2;
        col += tr * em * dens * dt;
        tr *= exp(-uDust * dens * dt * 2.4);
        if(tr < 0.015){ p = pn; break; }
      }
    }
    p = pn;
    path += dt;
  }

  float ring = uPhoton * exp(-pow((minR - 1.55) / 0.17, 2.0));
  col += vec3(1.0, 0.82, 0.58) * ring * (cap ? 0.55 : 1.0) * 0.9;

  if(!cap && tr > 0.004) col += tr * starField(normalize(v)) * uStars;

  col += uGlow * col * col * 0.7;                     // cheap bloom

  float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col += uHaze * vec3(0.10, 0.17, 0.42) * (1.0 - smoothstep(0.0, 0.55, lum));

  col *= uExposure * 1.35;
  col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);   // ACES-ish
  col = clamp(col, 0.0, 1.0);
  col = pow(col, vec3(1.0 / 2.2));
  col += (h12(gl_FragCoord.xy + vec2(fract(uTime * 13.7) * 91.0)) - 0.5) / 255.0;
  O = vec4(col, 1.0);
}`;
