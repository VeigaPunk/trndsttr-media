// The ground-level world: terrain, buildings, streets and water streamed around the camera for
// any point on Earth, in a local frame centred on (lat, lon): x east, y up, z south, in metres.
import * as THREE from 'three';

const TZ = 13, NZ = 14, FZ = 12;
export const MAXL = 8;
const R_EARTH_C = 40075016.686;

export const mercX = (lon) => (lon + 180) / 360;
export const mercY = (lat) => { const s = Math.sin(lat * Math.PI / 180); return 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI); };
export const mercLat = (my) => Math.atan(Math.sinh(Math.PI * (1 - 2 * my))) * 180 / Math.PI;

const COMMON = /* glsl */`
uniform vec3 uLightPos[${MAXL}]; uniform vec3 uLightCol[${MAXL}]; uniform vec3 uFog; uniform float uFogD; uniform float uTime;
vec3 fwLight(vec3 p, vec3 n){ vec3 s = vec3(0.0); for (int i = 0; i < ${MAXL}; i++){ vec3 d = uLightPos[i] - p; float r2 = dot(d,d); float nl = max(dot(n, d*inversesqrt(r2)), 0.0)*0.85 + 0.15; s += uLightCol[i]*nl*(45000.0/(r2 + 60000.0)); } return s; }
float fogF(float dist){ return 1.0 - exp(-pow(dist*uFogD, 1.4)); }
vec3 skyCol(vec3 d){ float h = clamp(d.y, 0.0, 1.0); vec3 zen = vec3(0.0035, 0.006, 0.017); vec3 c = mix(uFog, zen, pow(h, 0.42)); return c; }
float hash21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x*p.y); }
float hash11(float n){ return fract(sin(n*12.9898 + 4.1414)*43758.5453); }
`;

const TERRAIN_V = /* glsl */`varying vec3 vP; varying vec3 vN; void main(){ vP = position; vN = normal; gl_Position = projectionMatrix*viewMatrix*vec4(position, 1.0); }`;
const TERRAIN_F = COMMON + /* glsl */`
varying vec3 vP; varying vec3 vN;
void main(){
  vec3 n = normalize(vN); float slope = 1.0 - n.y;
  vec3 veg = vec3(0.03, 0.05, 0.028), rock = vec3(0.085, 0.08, 0.075), sand = vec3(0.11, 0.095, 0.07), urban = vec3(0.045, 0.045, 0.05);
  float grain = hash21(floor(vP.xz/6.0));
  vec3 alb = mix(mix(urban, veg, smoothstep(0.03, 0.12, slope)), rock, smoothstep(0.35, 0.6, slope));
  alb = mix(sand, alb, smoothstep(0.6, 3.2, vP.y + grain*1.2 + slope*30.0));
  alb *= 0.85 + 0.3*grain;
  vec3 amb = vec3(0.16, 0.2, 0.32)*(0.4 + 0.6*n.y) + vec3(0.32, 0.22, 0.12)*(0.25 + 0.5*(1.0 - slope));
  vec3 c = alb*(amb + fwLight(vP, n));
  if (vP.y < -0.3) c = mix(c, vec3(0.003, 0.006, 0.012), smoothstep(-0.3, -2.0, vP.y));
  float d = distance(vP, cameraPosition);
  gl_FragColor = vec4(mix(c, uFog, fogF(d)), 1.0);
}`;

const BUILD_V = /* glsl */`attribute vec2 aN; attribute vec4 aD; attribute float aKind; varying vec3 vP; varying vec3 vN; varying vec4 vD; varying float vK;
void main(){ vP = position; vK = aKind; vD = aD; vN = aKind > 0.5 ? vec3(0.0, 1.0, 0.0) : vec3(aN.x, 0.0, aN.y); gl_Position = projectionMatrix*viewMatrix*vec4(position, 1.0); }`;
const BUILD_F = COMMON + /* glsl */`
varying vec3 vP; varying vec3 vN; varying vec4 vD; varying float vK;
vec3 winAt(vec2 q, float seed, float frac, float lv){
  float s = lv < 0.5 ? 1.0 : exp2(lv); vec2 c = floor(q/s), f = fract(q/s);
  float lit = step(1.0 - frac, hash21(c + seed*91.7 + lv*37.0));
  lit = mix(lit, frac, smoothstep(2.0, 5.0, lv)*0.8);
  float kind = hash21(c*1.7 + seed*13.1);
  vec3 wc = kind < 0.62 ? vec3(1.0, 0.72, 0.38) : kind < 0.85 ? vec3(1.0, 0.86, 0.62) : vec3(0.72, 0.86, 1.0);
  wc *= 0.55 + 0.9*hash21(c*3.1 + seed);
  float win = lv < 0.5 ? smoothstep(0.14, 0.2, f.x)*smoothstep(0.86, 0.8, f.x)*smoothstep(0.22, 0.3, f.y)*smoothstep(0.82, 0.74, f.y) : 0.36;
  return wc*win*lit;
}
void main(){
  vec3 n = normalize(vN); float seed = floor(vD.z*4096.0 + 0.5)/4096.0; float d = distance(vP, cameraPosition);
  vec3 tone = mix(vec3(0.11, 0.105, 0.1), vec3(0.16, 0.15, 0.14), hash11(seed*7.0));
  vec3 amb = vec3(0.1, 0.13, 0.22)*(0.55 + 0.45*n.y);
  vec3 c; vec3 em = vec3(0.0);
  if (vK > 0.5) {
    c = tone*0.55*(amb + fwLight(vP, n)*1.5 + vec3(0.1, 0.07, 0.04));
  } else {
    float fw = 3.4, fh = 3.3;
    vec2 q = vec2(vD.x/fw, vD.y/fh); vec2 cell = floor(q), f = fract(q);
    float ground = step(cell.y, 0.5);
    float rr = hash21(cell + seed*91.7);
    float frac = mix(0.28, 0.62, hash11(seed*3.3));
    float fwq = max(fwidth(q.x), fwidth(q.y));
    float detail = 1.0 - smoothstep(0.3, 0.9, fwq*2.0);
    float L = fwq*2.0 > 1.0 ? log2(fwq*2.0) : 0.0; float l0 = floor(L);
    em = mix(winAt(q, seed, frac, l0), winAt(q, seed, frac, l0 + 1.0), smoothstep(0.25, 1.0, L - l0))*0.95;
    em += ground*vec3(1.0, 0.75, 0.45)*0.22*detail*step(0.3, rr);
    float street = exp(-vD.y/11.0);
    c = tone*(amb + fwLight(vP, n)*1.5 + vec3(0.5, 0.34, 0.18)*street);
    c *= 0.75 + 0.25*smoothstep(0.0, 0.08, f.y)*smoothstep(0.0, 0.04, f.x);
    float top = smoothstep(vD.w - 1.2, vD.w, vD.y); c *= 1.0 - 0.4*top;
  }
  float fg = fogF(d);
  gl_FragColor = vec4(mix(c + em, uFog, fg), 1.0);
}`;

const ROAD_V = /* glsl */`attribute vec4 aR; varying vec4 vR; varying vec3 vP; void main(){ vR = aR; vP = position; vec3 p = position; p.y += distance(position, cameraPosition)*0.0012; gl_Position = projectionMatrix*viewMatrix*vec4(p, 1.0); }`;
const ROAD_F = COMMON + /* glsl */`
varying vec4 vR; varying vec3 vP; uniform float uFar;
void main(){
  float u = vR.x, v = vR.y, bright = vR.z, seed = vR.w; float d = distance(vP, cameraPosition);
  float lu = (fract(u/34.0 + seed) - 0.5)*34.0;
  float lamp = exp(-lu*lu/70.0)*(0.3 + 0.7*smoothstep(0.2, 1.0, abs(v)));
  vec3 lc = hash11(seed*5.1) < 0.7 ? vec3(1.0, 0.6, 0.24) : vec3(0.85, 0.93, 1.0);
  float far = smoothstep(500.0, 2500.0, d);
  vec3 c = lc*(0.04 + mix(lamp, 0.3, far))*bright*0.38;
  // traffic: headlights one way, tail lights the other
  float lane = v > 0.0 ? 1.0 : -1.0; float cu = u*lane + uTime*(9.0 + 8.0*bright) + seed*300.0; float cellw = 26.0;
  float id = floor(cu/cellw); float cf = (fract(cu/cellw) - 0.5)*cellw;
  float has = step(1.0 - 0.42*bright*bright, hash11(id*1.31 + seed*77.0 + lane*3.0));
  float car = exp(-cf*cf/2.5)*exp(-pow((abs(v) - 0.45)*3.2, 2.0))*has*(1.0 - far);
  c += (lane > 0.0 ? vec3(1.0, 0.95, 0.85)*1.1 : vec3(1.0, 0.08, 0.04)*0.9)*car*step(0.4, bright);
  c *= mix(1.0, 0.55, uFar);
  gl_FragColor = vec4(c*(1.0 - fogF(d)), 1.0);
}`;

const WATER_V = /* glsl */`varying vec3 vP; void main(){ vP = position; vec3 p = position; p.y += distance(position, cameraPosition)*0.0004; gl_Position = projectionMatrix*viewMatrix*vec4(p, 1.0); }`;
const WATER_F = COMMON + /* glsl */`
varying vec3 vP;
vec2 wave(vec2 p, float t){
  vec2 g = vec2(0.0);
  g += vec2(0.8, 0.6)*cos(dot(p, vec2(0.8, 0.6))*0.09 + t*0.9)*0.05;
  g += vec2(-0.5, 0.86)*cos(dot(p, vec2(-0.5, 0.86))*0.23 + t*1.3)*0.05;
  g += vec2(0.2, -0.98)*cos(dot(p, vec2(0.2, -0.98))*0.61 + t*1.9)*0.04;
  g += vec2(0.93, -0.36)*cos(dot(p, vec2(0.93, -0.36))*1.37 + t*2.6)*0.035;
  g += vec2(-0.7, -0.7)*cos(dot(p, vec2(-0.7, -0.7))*3.1 + t*3.4)*0.025;
  return g;
}
void main(){
  vec3 V = cameraPosition - vP; float d = length(V); V /= d;
  float fade = 1.0/(1.0 + d*0.0012);
  vec2 g = wave(vP.xz, uTime)*(0.35 + 0.65*fade);
  vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
  vec3 R = reflect(-V, n); R.y = abs(R.y);
  float fres = 0.03 + 0.97*pow(1.0 - max(dot(V, n), 0.0), 5.0);
  vec3 c = vec3(0.0025, 0.005, 0.01) + skyCol(R)*fres*1.3;
  for (int i = 0; i < ${MAXL}; i++){
    vec3 L = uLightPos[i] - vP; float r2 = dot(L, L); L *= inversesqrt(r2);
    float s = max(dot(R, L), 0.0);
    float spec = pow(s, 260.0)*2.0 + pow(s, 28.0)*0.16 + pow(s, 5.0)*0.012;
    c += uLightCol[i]*spec*(400000.0/(r2 + 400000.0));
  }
  gl_FragColor = vec4(mix(c, uFog, fogF(d)), 1.0);
}`;

const SKY_V = /* glsl */`varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix*vec4(mat3(viewMatrix)*position, 1.0); gl_Position = p.xyww; }`;
const SKY_F = COMMON + /* glsl */`
varying vec3 vD;
float h3(vec3 p){ p = fract(p*0.3183099 + 0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x + p.y + p.z)); }
void main(){
  vec3 d = normalize(vD); vec3 c = skyCol(d);
  if (d.y < 0.0) c = mix(uFog, uFog*0.4, smoothstep(0.0, -0.3, d.y));
  vec3 q = d*170.0; vec3 cell = floor(q); vec3 f = fract(q) - 0.5;
  float h = h3(cell); vec3 off = vec3(h3(cell + 7.1), h3(cell + 3.7), h3(cell + 9.2)) - 0.5;
  float star = step(0.955, h)*smoothstep(0.2, 0.0, length(f - off*0.55));
  float tw = 0.7 + 0.3*sin(uTime*(2.0 + 6.0*h) + h*40.0);
  vec3 sc = mix(vec3(1.0, 0.85, 0.7), vec3(0.75, 0.85, 1.0), h3(cell + 1.3));
  c += sc*star*tw*pow((h - 0.955)/0.045, 2.0)*1.3*smoothstep(0.02, 0.25, d.y);
  // a soft band of the Milky Way
  float mw = exp(-pow(dot(d, normalize(vec3(0.35, 0.5, -0.8)))*3.2, 2.0)); c += vec3(0.008, 0.009, 0.014)*mw*smoothstep(0.05, 0.5, d.y);
  for (int i = 0; i < ${MAXL}; i++){ vec3 L = normalize(uLightPos[i] - cameraPosition); float s = max(dot(d, L), 0.0); c += uLightCol[i]*(pow(s, 24.0)*0.006 + pow(s, 3.0)*0.0012); }
  gl_FragColor = vec4(c, 1.0);
}`;

function terrainIndex(n) {
  const quads = (n - 1) * (n - 1) + 4 * (n - 1); const idx = new Uint32Array(quads * 6); let o = 0;
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i, b = a + 1, c = a + n, d = c + 1; idx[o++] = a; idx[o++] = c; idx[o++] = b; idx[o++] = b; idx[o++] = c; idx[o++] = d; }
  const s = n * n; const edges = [[(i) => i, s], [(i) => (n - 1) * n + i, s + n], [(i) => i * n, s + 2 * n], [(i) => i * n + n - 1, s + 3 * n]];
  for (const [g, base] of edges) for (let i = 0; i < n - 1; i++) { const a = g(i), b = g(i + 1), c = base + i, d = base + i + 1; idx[o++] = a; idx[o++] = c; idx[o++] = b; idx[o++] = b; idx[o++] = c; idx[o++] = d; idx[o++] = a; idx[o++] = b; idx[o++] = c; idx[o++] = b; idx[o++] = d; idx[o++] = c; }
  return new THREE.BufferAttribute(idx.slice(0, o), 1);
}

export class LocalWorld {
  constructor({ quality = 2 } = {}) {
    this.q = quality;
    this.RT = quality >= 2 ? 2 : 1; this.RN = quality >= 2 ? 2 : 1; this.step = quality >= 1 ? 1 : 2;
    this.group = new THREE.Group();
    this.lightPos = Array.from({ length: MAXL }, () => new THREE.Vector3()); this.lightCol = Array.from({ length: MAXL }, () => new THREE.Vector3());
    this.uniforms = { uLightPos: { value: this.lightPos }, uLightCol: { value: this.lightCol }, uFog: { value: new THREE.Color(0.03, 0.026, 0.038) }, uFogD: { value: 1 / 9000 }, uTime: { value: 0 } };
    const mk = (v, f, extra = {}) => new THREE.ShaderMaterial({ uniforms: { ...this.uniforms, ...(extra.uniforms || {}) }, vertexShader: v, fragmentShader: f, ...(extra.opts || {}) });
    this.mat = {
      terrain: mk(TERRAIN_V, TERRAIN_F),
      building: mk(BUILD_V, BUILD_F),
      road: mk(ROAD_V, ROAD_F, { uniforms: { uFar: { value: 0 } }, opts: { blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8, side: THREE.DoubleSide } }),
      roadFar: mk(ROAD_V, ROAD_F, { uniforms: { uFar: { value: 1 } }, opts: { blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8, side: THREE.DoubleSide } }),
      water: mk(WATER_V, WATER_F, { opts: { polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2, side: THREE.DoubleSide } }),
      sky: mk(SKY_V, SKY_F, { opts: { side: THREE.BackSide, depthTest: false, depthWrite: false } }),
    };
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), this.mat.sky); this.sky.frustumCulled = false; this.sky.renderOrder = -10;
    this.group.add(this.sky);
    this.tiles = new Map(); this.heights = new Map(); this.jobs = new Map(); this.nextId = 1; this.pending = 0; this.epoch = 0;
    this.indexCache = new Map(); this.stats = { buildings: 0, tiles: 0 };
    const nw = Math.max(2, Math.min(4, (navigator.hardwareConcurrency || 4) - 1));
    this.workers = Array.from({ length: nw }, () => { const w = new Worker(new URL('./tiles.worker.js', import.meta.url), { type: 'module' }); w.onmessage = (e) => this.onResult(e.data); return w; });
    this.rr = 0; this.lastKey = '';
  }
  setOrigin(lat, lon) {
    this.epoch++;
    for (const t of this.tiles.values()) this.drop(t);
    this.tiles.clear(); this.heights.clear(); this.lastKey = ''; this.stats.buildings = 0;
    this.lat = lat; this.lon = lon; this.mx0 = mercX(lon); this.my0 = mercY(lat); this.C = R_EARTH_C * Math.cos(lat * Math.PI / 180);
    this.proj = { mx0: this.mx0, my0: this.my0, C: this.C };
  }
  toLatLon(x, z) { return [mercLat(this.my0 + z / this.C), (this.mx0 + x / this.C) * 360 - 180]; }
  fromLatLon(lat, lon) { return [(mercX(lon) - this.mx0) * this.C, (mercY(lat) - this.my0) * this.C]; }
  drop(t) { if (t.meshes) for (const m of t.meshes) { this.group.remove(m); m.geometry.dispose(); } if (t.kind === 'terrain') this.heights.delete(t.x + '/' + t.y); if (t.count) this.stats.buildings -= t.count; }
  request(kind, z, x, y, want) {
    const key = kind + '/' + z + '/' + x + '/' + y; if (this.tiles.has(key)) return;
    const t = { key, kind, z, x, y, meshes: null, loaded: false }; this.tiles.set(key, t);
    const id = this.nextId++; this.jobs.set(id, { t, epoch: this.epoch }); this.pending++;
    this.workers[this.rr++ % this.workers.length].postMessage({ id, kind: kind === 'terrain' ? 'terrain' : 'vector', z, x, y, proj: this.proj, step: this.step, want });
  }
  onResult(m) {
    const job = this.jobs.get(m.id); if (!job) return; this.jobs.delete(m.id); this.pending--;
    const t = job.t; t.loaded = true;
    if (job.epoch !== this.epoch || !this.tiles.has(t.key) || !m.ok || !m.data || m.data.empty) return;
    const d = m.data; t.meshes = [];
    const add = (geo, mat, order = 0) => { const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = true; mesh.renderOrder = order; geo.computeBoundingSphere(); this.group.add(mesh); t.meshes.push(mesh); };
    if (t.kind === 'terrain') {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(d.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(d.nor, 3));
      if (!this.indexCache.has(d.n)) this.indexCache.set(d.n, terrainIndex(d.n)); g.setIndex(this.indexCache.get(d.n));
      add(g, this.mat.terrain); this.heights.set(t.x + '/' + t.y, d.heights);
    } else {
      if (d.buildings && d.buildings.index.length) {
        const g = new THREE.BufferGeometry(); const ib = new THREE.InterleavedBuffer(d.buildings.data, 10);
        g.setAttribute('position', new THREE.InterleavedBufferAttribute(ib, 3, 0)); g.setAttribute('aN', new THREE.InterleavedBufferAttribute(ib, 2, 3));
        g.setAttribute('aD', new THREE.InterleavedBufferAttribute(ib, 4, 5)); g.setAttribute('aKind', new THREE.InterleavedBufferAttribute(ib, 1, 9));
        g.setIndex(new THREE.BufferAttribute(d.buildings.index, 1)); add(g, this.mat.building); t.count = d.buildingCount; this.stats.buildings += t.count;
      }
      if (d.water && d.water.index.length) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(d.water.data, 3)); g.setIndex(new THREE.BufferAttribute(d.water.index, 1)); add(g, this.mat.water, 1); }
      if (d.roads && d.roads.index.length) {
        const g = new THREE.BufferGeometry(); const ib = new THREE.InterleavedBuffer(d.roads.data, 7);
        g.setAttribute('position', new THREE.InterleavedBufferAttribute(ib, 3, 0)); g.setAttribute('aR', new THREE.InterleavedBufferAttribute(ib, 4, 3));
        g.setIndex(new THREE.BufferAttribute(d.roads.index, 1)); add(g, t.kind === 'far' ? this.mat.roadFar : this.mat.road, 5);
      }
    }
  }
  update(cam) {
    this.sky.position.copy(cam);
    const mx = this.mx0 + cam.x / this.C, my = this.my0 + cam.z / this.C;
    const tx = Math.floor(mx * (1 << TZ)), ty = Math.floor(my * (1 << TZ)), nx = Math.floor(mx * (1 << NZ)), ny = Math.floor(my * (1 << NZ));
    const key = tx + '/' + ty + '/' + nx + '/' + ny; if (key === this.lastKey) return; this.lastKey = key;
    const want = new Set(); const keep = new Set();
    const ring = (kind, z, cx, cy, r, w) => {
      const list = [];
      for (let dy = -r - 1; dy <= r + 1; dy++) for (let dx = -r - 1; dx <= r + 1; dx++) { const k = kind + '/' + z + '/' + (cx + dx) + '/' + (cy + dy); keep.add(k); if (Math.abs(dx) <= r && Math.abs(dy) <= r) list.push([dx * dx + dy * dy, cx + dx, cy + dy]); }
      list.sort((a, b) => a[0] - b[0]); for (const [, x, y] of list) { want.add(kind + '/' + z + '/' + x + '/' + y); this.request(kind, z, x, y, w); }
    };
    ring('terrain', TZ, tx, ty, this.RT);
    ring('near', NZ, nx, ny, this.RN, { buildings: true, roads: true });
    // far tiles: water and main roads for everything the terrain covers
    const f0x = (tx - this.RT) >> 1, f1x = (tx + this.RT) >> 1, f0y = (ty - this.RT) >> 1, f1y = (ty + this.RT) >> 1;
    for (let y = f0y - 1; y <= f1y + 1; y++) for (let x = f0x - 1; x <= f1x + 1; x++) { const k = 'far/' + FZ + '/' + x + '/' + y; keep.add(k); if (x >= f0x && x <= f1x && y >= f0y && y <= f1y) this.request('far', FZ, x, y, { water: true, roads: true, majorOnly: true }); }
    for (const [k, t] of this.tiles) if (!keep.has(k)) { this.drop(t); this.tiles.delete(k); }
  }
  heightAt(x, z) {
    const s = 1 << TZ; const fx = (this.mx0 + x / this.C) * s, fy = (this.my0 + z / this.C) * s; const tx = Math.floor(fx), ty = Math.floor(fy);
    const g = this.heights.get(tx + '/' + ty); if (!g) return 0;
    let u = (fx - tx) * 256, v = (fy - ty) * 256; const i = Math.min(255, u | 0), j = Math.min(255, v | 0); u -= i; v -= j; const o = j * 257 + i;
    return (g[o] * (1 - u) + g[o + 1] * u) * (1 - v) + (g[o + 257] * (1 - u) + g[o + 258] * u) * v;
  }
  hasGround(x, z) { const s = 1 << TZ; return this.heights.has(Math.floor((this.mx0 + x / this.C) * s) + '/' + Math.floor((this.my0 + z / this.C) * s)); }
}
