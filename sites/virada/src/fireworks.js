// Stateless GPU fireworks. Every star's position is a closed-form function of (time - burst time),
// so nothing is simulated on the CPU and any moment can be drawn directly (which is also how the
// films are rendered frame by frame).
import * as THREE from 'three';

export const MAX_SHELLS = 224;
const USER_SLOTS = 32;
const STARS = 150, TRAIL = 6, RISE = 14, ROWS = 5;
export const STARS_PER_SHELL = STARS;
export const T = { PEONY: 0, CHRYS: 1, WILLOW: 2, RING: 3, PALM: 4, STROBE: 5, SHAPE: 6, DOUBLE: 7 };
export const LIFE = [2.6, 3.2, 5.2, 2.6, 3.6, 3.4, 4.2, 2.8];
export const COLORS = {
  red: [1.0, 0.12, 0.08], green: [0.15, 1.0, 0.25], blue: [0.22, 0.42, 1.0], gold: [1.0, 0.72, 0.28], silver: [1.0, 0.95, 0.88],
  purple: [0.68, 0.28, 1.0], orange: [1.0, 0.45, 0.08], turquoise: [0.15, 1.0, 0.85], pink: [1.0, 0.3, 0.55], yellow: [1.0, 0.92, 0.2],
};

const VERT = /* glsl */`
uniform sampler2D uShells; uniform sampler2D uShape;
uniform float uTime, uPx, uMinPx, uMaxPx; uniform vec3 uCam;
attribute float aShell, aIdx, aTrail; attribute vec4 aRnd;
varying vec3 vCol;
const float PI = 3.14159265;
vec3 sph(float u, float v){ float z = 1.0 - 2.0*u; float r = sqrt(max(0.0, 1.0 - z*z)); float a = 2.0*PI*v; return vec3(r*cos(a), z, r*sin(a)); }
float h1(float n){ return fract(sin(n*12.9898 + 4.1414)*43758.5453); }
void main(){
  int s = int(aShell + 0.5);
  vec4 r0 = texelFetch(uShells, ivec2(s,0), 0); // burst xyz, t0
  vec4 r1 = texelFetch(uShells, ivec2(s,1), 0); // colour 1, type
  vec4 r2 = texelFetch(uShells, ivec2(s,2), 0); // colour 2, speed
  vec4 r3 = texelFetch(uShells, ivec2(s,3), 0); // up, scale
  vec4 r4 = texelFetch(uShells, ivec2(s,4), 0); // rise height, life, seed, rise time
  float t = uTime - r0.w, life = r4.y, scale = r3.w, seed = r4.z, speed = r2.w;
  vec3 up = r3.xyz, org = r0.xyz;
  int type = int(r1.w + 0.5);
  vec3 pos = org; vec3 col = vec3(0.0); float size = 0.0; float bright = 0.0;
  gl_Position = vec4(0.0, 0.0, 2.0, 1.0); gl_PointSize = 0.0; vCol = vec3(0.0);
  if (life <= 0.0) return;
  vec3 ref = abs(up.y) < 0.95 ? vec3(0.0,1.0,0.0) : vec3(1.0,0.0,0.0);
  vec3 tx = normalize(cross(ref, up)), bz = cross(up, tx);
  if (aTrail < -1.5) {            // burst flash
    if (t < 0.0 || t > 0.22) return;
    bright = 1.3*(1.0 - t/0.22); size = speed*0.3; col = mix(vec3(1.0), r1.rgb, 0.35);
  } else if (aTrail < -0.5) {     // rising comet
    float tr = t + r4.w - aIdx*0.03;
    if (tr < 0.0 || t > 0.0) return;
    float u = clamp(tr/r4.w, 0.0, 1.0);
    float hgt = r4.x*(1.0 - (1.0-u)*(1.0-u));
    vec3 wob = (tx*sin(tr*9.0 + seed*20.0) + bz*cos(tr*7.0 + seed*9.0))*1.2;
    pos = org - up*scale*(r4.x - hgt) + wob*scale*u;
    bright = 0.55*(1.0 - aIdx/float(${RISE}))*(0.6 + 0.4*h1(aIdx + floor(uTime*30.0)));
    size = 1.3; col = vec3(1.0, 0.72, 0.38);
  } else {
    float dt = type == ${T.WILLOW} ? 0.13 : (type == ${T.CHRYS} || type == ${T.PALM}) ? 0.07 : 0.035;
    float a = t - aTrail*dt;
    if (a < 0.0 || a > life) return;
    float k = 1.5, g = 3.2, sp = speed*(0.82 + 0.18*aRnd.z);
    vec3 d = sph(aRnd.x, aRnd.y);
    vec3 c1 = r1.rgb, c2 = r2.rgb;
    if (type == ${T.CHRYS}) { k = 1.25; }
    else if (type == ${T.WILLOW}) { k = 1.0; g = 5.2; sp *= 0.62; }
    else if (type == ${T.RING}) { float an = 2.0*PI*aRnd.x; vec3 q = vec3(cos(an), 0.0, sin(an)); float tl = (seed - 0.5)*2.2; d = vec3(q.x, q.z*sin(tl), q.z*cos(tl)); sp = speed*(0.97 + 0.03*aRnd.z); if (aRnd.w < 0.3) { sp *= 0.55; c1 = c2; } }
    else if (type == ${T.PALM}) { float arm = floor(aRnd.x*9.0); d = sph(0.32*h1(arm + seed*31.0), h1(arm*3.7 + seed*17.0)); d = normalize(d + 0.06*(sph(aRnd.y, aRnd.w) )); sp = speed*(0.25 + 0.75*aRnd.z); k = 1.1; g = 4.5; }
    else if (type == ${T.STROBE}) { sp *= 0.9; }
    else if (type == ${T.DOUBLE}) { if (aRnd.w < 0.42) { sp *= 0.5; c1 = c2; } }
    vec3 v0 = (tx*d.x + up*d.y + bz*d.z)*sp;
    vec3 G = -up*g;
    float e = 1.0 - exp(-k*a);
    pos = org + scale*((v0 - G/k)*e/k + (G/k)*a);
    if (type == ${T.SHAPE}) {
      vec2 sh = texelFetch(uShape, ivec2(int(aIdx + 0.5), int(seed*64.0 + 0.5)), 0).xy;
      vec3 tc = uCam - org; tc -= up*dot(tc, up); vec3 rt = normalize(cross(up, normalize(tc + vec3(1e-4))));
      if (aTrail > 0.5) return;
      float grow = 1.0 - exp(-3.2*a);
      pos = org + scale*((rt*sh.x + up*sh.y)*speed*0.62*grow - up*0.5*a*a - up*0.8*a + (tx*d.x + bz*d.z)*1.5*a);
    }
    float u = a/life;
    col = mix(c1, c2, smoothstep(0.25, 0.85, u));
    col = mix(vec3(1.0, 0.95, 0.85), col, smoothstep(0.0, 0.18, a));
    float fl = 0.72 + 0.28*h1(aRnd.w*91.0 + floor(uTime*24.0));
    bright = (1.0 - smoothstep(0.55, 1.0, u))*fl;
    if (type == ${T.WILLOW}) { col = mix(vec3(1.0,0.78,0.36), vec3(1.0,0.38,0.08), u); bright = (1.0 - smoothstep(0.7, 1.0, u))*fl; }
    if (type == ${T.STROBE}) { float tw = step(0.55, h1(aRnd.w*57.0 + floor(uTime*14.0 + aRnd.x*5.0))); bright *= mix(1.0, tw*2.2, smoothstep(0.25, 0.5, u)); col = mix(col, vec3(1.0), smoothstep(0.3, 0.6, u)); }
    float tf = 1.0 - aTrail/float(${TRAIL});
    bright *= tf*tf*(aTrail < 0.5 ? 1.5 : 0.75);
    size = aTrail < 0.5 ? 2.3 : 1.5;
    if (type == ${T.SHAPE}) { size *= 1.25; bright *= 1.3; }
  }
  vec4 mv = viewMatrix*vec4(pos, 1.0);
  float dist = -mv.z;
  float px = size*scale*uPx/max(dist, 1e-6);
  float att = min(1.0, (px*px)/(uMinPx*uMinPx));
  vCol = col*bright*max(att, 0.12);
  gl_Position = projectionMatrix*mv;
  gl_PointSize = clamp(px, uMinPx, uMaxPx);
}`;
const FRAG = /* glsl */`
varying vec3 vCol;
void main(){ vec2 p = gl_PointCoord*2.0 - 1.0; float r2 = dot(p,p); if (r2 > 1.0) discard; float a = exp(-r2*3.2) - 0.04; gl_FragColor = vec4(vCol*a*2.4, 1.0); }`;

// Point sets for shaped shells: digits, a heart and a star, sampled from the outline.
function buildShapes() {
  const glyphs = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '\u2665', '\u2605'];
  const data = new Float32Array(STARS * 64 * 4);
  const S = 160;
  const cv = typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(S, S) : Object.assign(document.createElement('canvas'), { width: S, height: S });
  const cx = cv.getContext('2d', { willReadFrequently: true });
  glyphs.forEach((g, row) => {
    cx.fillStyle = '#000'; cx.fillRect(0, 0, S, S); cx.fillStyle = '#fff';
    cx.font = '700 132px "Helvetica Neue", Arial, sans-serif'; cx.textAlign = 'center'; cx.textBaseline = 'middle';
    cx.fillText(g, S / 2, S / 2 + 6);
    const d = cx.getImageData(0, 0, S, S).data; const on = (x, y) => x >= 0 && y >= 0 && x < S && y < S && d[(y * S + x) * 4] > 128;
    const edge = [];
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) if (on(x, y) && !(on(x - 1, y) && on(x + 1, y) && on(x, y - 1) && on(x, y + 1))) edge.push([x, y]);
    // order the outline greedily so that evenly spaced picks trace it
    const pick = [];
    if (edge.length) {
      const used = new Uint8Array(edge.length); let cur = 0; const order = [0]; used[0] = 1;
      for (let n = 1; n < edge.length; n++) { let best = -1, bd = 1e9; for (let i = 0; i < edge.length; i++) if (!used[i]) { const dd = (edge[i][0] - edge[cur][0]) ** 2 + (edge[i][1] - edge[cur][1]) ** 2; if (dd < bd) { bd = dd; best = i; } } used[best] = 1; order.push(best); cur = best; }
      for (let i = 0; i < STARS; i++) pick.push(edge[order[Math.floor(i * order.length / STARS)]]);
    }
    for (let i = 0; i < STARS; i++) { const p = pick[i] || [S / 2, S / 2]; const o = (row * STARS + i) * 4; data[o] = (p[0] - S / 2) / (S / 2) * 0.8; data[o + 1] = -(p[1] - S / 2) / (S / 2); }
  });
  const tex = new THREE.DataTexture(data, STARS, 64, THREE.RGBAFormat, THREE.FloatType);
  tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.needsUpdate = true;
  return tex;
}
export const SHAPE_ROW = { heart: 10, star: 11 };
let sharedShapes = null;

export class Fireworks {
  constructor() {
    const per = STARS * TRAIL + RISE + 1, total = MAX_SHELLS * per;
    const aShell = new Float32Array(total), aIdx = new Float32Array(total), aTrail = new Float32Array(total), aRnd = new Float32Array(total * 4);
    let seed = 1234567; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
    let o = 0;
    for (let s = 0; s < MAX_SHELLS; s++) {
      for (let i = 0; i < STARS; i++) { const r = [rnd(), rnd(), rnd(), rnd()]; for (let j = 0; j < TRAIL; j++) { aShell[o] = s; aIdx[o] = i; aTrail[o] = j; aRnd.set(r, o * 4); o++; } }
      for (let i = 0; i < RISE; i++) { aShell[o] = s; aIdx[o] = i; aTrail[o] = -1; aRnd.set([rnd(), rnd(), rnd(), rnd()], o * 4); o++; }
      aShell[o] = s; aIdx[o] = 0; aTrail[o] = -2; o++;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(total * 3), 3));
    g.setAttribute('aShell', new THREE.BufferAttribute(aShell, 1)); g.setAttribute('aIdx', new THREE.BufferAttribute(aIdx, 1));
    g.setAttribute('aTrail', new THREE.BufferAttribute(aTrail, 1)); g.setAttribute('aRnd', new THREE.BufferAttribute(aRnd, 4));
    this.per = per; this.geometry = g;
    this.data = new Float32Array(MAX_SHELLS * ROWS * 4);
    this.tex = new THREE.DataTexture(this.data, MAX_SHELLS, ROWS, THREE.RGBAFormat, THREE.FloatType);
    this.tex.minFilter = this.tex.magFilter = THREE.NearestFilter;
    if (!sharedShapes) sharedShapes = buildShapes();
    this.uniforms = { uShells: { value: this.tex }, uShape: { value: sharedShapes }, uTime: { value: 0 }, uPx: { value: 800 }, uMinPx: { value: 1.6 }, uMaxPx: { value: 90 }, uCam: { value: new THREE.Vector3() } };
    this.material = new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: VERT, fragmentShader: FRAG, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, transparent: true });
    this.points = new THREE.Points(g, this.material); this.points.frustumCulled = false; this.points.renderOrder = 50;
    this.shells = new Array(MAX_SHELLS).fill(null);
    this.cursor = 0; this.lastT = -1e9; this.userCursor = 0; this.schedule = null;
    this.clear();
  }
  clear() { this.data.fill(0); this.shells.fill(null); this.tex.needsUpdate = true; this.cursor = 0; }
  write(slot, sh) {
    const d = this.data, W = MAX_SHELLS * 4, o = slot * 4;
    const up = sh.up || [0, 1, 0], c1 = sh.c1, c2 = sh.c2 || sh.c1, life = sh.life || LIFE[sh.type];
    d[o] = sh.pos[0]; d[o + 1] = sh.pos[1]; d[o + 2] = sh.pos[2]; d[o + 3] = sh.t0;
    d[W + o] = c1[0]; d[W + o + 1] = c1[1]; d[W + o + 2] = c1[2]; d[W + o + 3] = sh.type;
    d[2 * W + o] = c2[0]; d[2 * W + o + 1] = c2[1]; d[2 * W + o + 2] = c2[2]; d[2 * W + o + 3] = sh.speed || 60;
    d[3 * W + o] = up[0]; d[3 * W + o + 1] = up[1]; d[3 * W + o + 2] = up[2]; d[3 * W + o + 3] = sh.scale || 1;
    d[4 * W + o] = sh.riseH ?? 180; d[4 * W + o + 1] = life; d[4 * W + o + 2] = sh.type === T.SHAPE ? (sh.shape || 0) / 64 : (sh.seed ?? 0.5); d[4 * W + o + 3] = sh.riseT ?? 1.8;
    sh.life = life; sh.riseT = sh.riseT ?? 1.8; this.shells[slot] = sh; this.tex.needsUpdate = true;
  }
  // One-off shell (a click): uses its own slots so it never displaces the scheduled show.
  add(sh) { const slot = MAX_SHELLS - USER_SLOTS + (this.userCursor++ % USER_SLOTS); this.write(slot, sh); return sh; }
  // Bring the slots in line with a sorted schedule at time t. Slot = index mod pool, so any time
  // can be reached directly and gives the same picture.
  sync(schedule, t) {
    if (schedule !== this.schedule || t < this.lastT - 0.001) { const keep = this.shells.slice(MAX_SHELLS - USER_SLOTS); this.clear(); this.schedule = schedule; keep.forEach((s, i) => { if (s) this.write(MAX_SHELLS - USER_SLOTS + i, s); }); }
    this.lastT = t;
    const n = schedule.length, pool = MAX_SHELLS - USER_SLOTS;
    while (this.cursor < n && schedule[this.cursor].t0 - (schedule[this.cursor].riseT ?? 1.8) <= t + 0.05) {
      const sh = schedule[this.cursor];
      if (sh.t0 + (sh.life || LIFE[sh.type]) > t) this.write(this.cursor % pool, sh);
      this.cursor++;
    }
  }
  update(t, camera, viewportH) {
    this.uniforms.uTime.value = t; this.uniforms.uCam.value.copy(camera.position);
    this.uniforms.uPx.value = viewportH / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
    this.uniforms.uMinPx.value = Math.max(1.5, viewportH / 620);
    this.uniforms.uMaxPx.value = viewportH / 9;
  }
  // The brightest bursts right now, as point lights for the terrain, buildings and water.
  lights(t, pos, col, max) {
    const found = [];
    for (const sh of this.shells) {
      if (!sh) continue; const a = t - sh.t0; if (a < 0 || a > sh.life) continue;
      const u = a / sh.life; const I = 1.5 * Math.exp(-a * 7) + 1.0 * (1 - u) * (1 - u);
      found.push([I * Math.min(1.6, (sh.speed || 60) / 100), sh, u]);
    }
    found.sort((a, b) => b[0] - a[0]);
    for (let i = 0; i < max; i++) {
      if (i < found.length) {
        const [I, sh, u] = found[i]; const c2 = sh.c2 || sh.c1; const m = Math.min(1, Math.max(0, (u - 0.25) / 0.6));
        pos[i].set(sh.pos[0], sh.pos[1] - 20 * u, sh.pos[2]);
        col[i].set((sh.c1[0] * (1 - m) + c2[0] * m) * I, (sh.c1[1] * (1 - m) + c2[1] * m) * I, (sh.c1[2] * (1 - m) + c2[2] * m) * I);
      } else col[i].set(0, 0, 0);
    }
    return found.length;
  }
}

// ---------- shows ----------
export function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
const PALETTES = [['gold', 'silver'], ['red', 'gold'], ['green', 'yellow', 'blue'], ['purple', 'pink', 'turquoise'], ['blue', 'silver', 'turquoise'], ['orange', 'red', 'yellow'], ['green', 'gold'], ['pink', 'silver']];
const MIX = [T.PEONY, T.PEONY, T.CHRYS, T.CHRYS, T.DOUBLE, T.RING, T.PALM, T.WILLOW, T.STROBE, T.PEONY];

// A show is a plain sorted list of shells, generated from a seed.
//   sites: [{x,y,z}] launch points (ground); from..to in seconds; rate shells per second per site.
export function makeShow({ seed = 1, sites, from = 0, to = 60, rate = 0.5, alt = [150, 280], power = [105, 180], finale = 0, digits = null, palette = null, hearts = 0.04 }) {
  const R = rng(seed), out = [];
  const pick = (a) => a[Math.floor(R() * a.length)];
  sites.forEach((site, si) => {
    let t = from + R() * 1.5 / rate;
    while (t < to) {
      const fin = finale && t > to - finale;
      const pal = palette || PALETTES[(Math.floor(t / 7) + (si % 2)) % PALETTES.length];
      let type = pick(MIX); if (fin) type = pick([T.WILLOW, T.CHRYS, T.STROBE, T.PALM, T.PEONY]);
      const c1 = COLORS[fin && R() < 0.5 ? 'gold' : pick(pal)], c2 = R() < 0.45 ? COLORS[pick(pal)] : c1;
      const h = alt[0] + R() * (alt[1] - alt[0]);
      const sh = { t0: t + 1.8, pos: [site.x + (R() - 0.5) * 70, site.y + h, site.z + (R() - 0.5) * 70], type, c1, c2, speed: power[0] + R() * (power[1] - power[0]), seed: R(), riseH: h, riseT: 1.5 + h / 500 };
      if (R() < hearts && !fin) { sh.type = T.SHAPE; sh.shape = SHAPE_ROW.heart; sh.c1 = sh.c2 = COLORS[sh.shape === SHAPE_ROW.heart ? pick(['red', 'pink', 'turquoise']) : 'gold']; sh.speed = 95; }
      sh.t0 = t + sh.riseT;
      out.push(sh);
      t += (-Math.log(1 - R() * 0.98) / rate) * (fin ? 0.22 : 1);
    }
  });
  if (digits) out.push(...digitShells(digits));
  out.sort((a, b) => (a.t0 - a.riseT) - (b.t0 - b.riseT));
  return out;
}
// "2027" written in the sky: one shaped shell per digit, side by side along `right`.
export function digitShells({ text = '2027', t0, center, right, spacing = 95, color = COLORS.gold, speed = 120, riseH = 260, repeat = 1, gap = 0.12 }) {
  const out = [];
  for (let r = 0; r < repeat; r++) [...text].forEach((ch, i) => {
    const k = i - (text.length - 1) / 2;
    out.push({ t0: t0 + r * 4.4 + i * gap, pos: [center[0] + right[0] * k * spacing, center[1], center[2] + right[2] * k * spacing], type: T.SHAPE, shape: +ch, c1: color, c2: color, speed, riseH, riseT: 2.2, seed: 0, life: 4.4 });
  });
  return out;
}
