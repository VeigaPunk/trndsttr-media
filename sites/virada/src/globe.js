// The planet from orbit: NASA Blue Marble by day, NASA Black Marble city lights by night, lit by
// the real position of the sun for a given UTC time, with a firework show over every city.
import * as THREE from 'three';
import { Fireworks, T, COLORS, rng } from './fireworks.js';

export const EXAG = 4200;            // fireworks are drawn this many times larger than life from orbit
export const GS = EXAG / 6371000;    // metres -> globe units
export const YEAR_START = Date.UTC(2026, 11, 31, 10, 0, 0); // midnight in UTC+14
export const YEAR_END = Date.UTC(2027, 0, 1, 12, 0, 0);     // midnight in UTC-12
const NEW_YEAR = Date.UTC(2027, 0, 1, 0, 0, 0);

export function llToVec(lat, lon, r = 1, out = new THREE.Vector3()) {
  const a = lat * Math.PI / 180, b = lon * Math.PI / 180;
  return out.set(r * Math.cos(a) * Math.cos(b), r * Math.sin(a), -r * Math.cos(a) * Math.sin(b));
}
export function vecToLL(v) { const r = v.length(); return [Math.asin(v.y / r) * 180 / Math.PI, Math.atan2(-v.z, v.x) * 180 / Math.PI]; }
export function sunDir(ms, out = new THREE.Vector3()) {
  const d = new Date(ms); const h = d.getUTCHours() + d.getUTCMinutes() / 60 + d.getUTCSeconds() / 3600;
  const doy = (Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) - Date.UTC(d.getUTCFullYear(), 0, 0)) / 864e5;
  const decl = -23.44 * Math.cos(2 * Math.PI * (doy + 10) / 365.25);
  return llToVec(decl, -(h - 12) * 15, 1, out);
}

const EARTH_V = /* glsl */`varying vec2 vUv; varying vec3 vN; varying vec3 vP; void main(){ vUv = uv; vN = normalize(position); vP = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.0); }`;
const EARTH_F = /* glsl */`
uniform sampler2D uDay, uNight; uniform vec3 uSun; uniform float uLine, uMidLon, uGlow; varying vec2 vUv; varying vec3 vN; varying vec3 vP;
void main(){
  vec3 n = normalize(vN); vec3 V = normalize(cameraPosition - vP); float nl = dot(n, uSun);
  vec3 day = texture2D(uDay, vUv).rgb; vec3 night = texture2D(uNight, vUv).rgb;
  float lum = max(night.r, night.g);
  vec3 lights = vec3(1.0, 0.74, 0.44)*(pow(lum, 1.55)*2.6 + smoothstep(0.1, 0.5, lum)*0.25)*uGlow;
  float dayF = smoothstep(-0.16, 0.14, nl);
  float ocean = smoothstep(0.02, 0.09, day.b - max(day.r, day.g)*0.92);
  vec3 H = normalize(uSun + V); float spec = pow(max(dot(n, H), 0.0), 60.0)*ocean*0.5;
  vec3 lit = day*(0.035 + 1.15*max(nl, 0.0)) + vec3(1.0, 0.9, 0.75)*spec*max(nl, 0.0);
  float dl = dot(day, vec3(0.3, 0.5, 0.2)); vec3 dark = mix(vec3(dl), day, 0.5)*vec3(0.1, 0.13, 0.2) + lights;
  vec3 c = mix(dark, lit, dayF);
  c += vec3(1.0, 0.45, 0.2)*0.06*smoothstep(0.0, 0.14, nl)*smoothstep(0.28, 0.14, nl)*(1.0 - ocean*0.5); // terminator warmth
  float rim = pow(1.0 - max(dot(n, V), 0.0), 3.2);
  c += vec3(0.22, 0.42, 1.0)*rim*(0.10 + 0.85*smoothstep(-0.25, 0.35, nl));
  if (uLine > 0.0) {
    float lon = atan(-n.z, n.x); float dl = lon - uMidLon; dl = atan(sin(dl), cos(dl));
    float w = cos(asin(clamp(n.y, -1.0, 1.0)));
    c += vec3(1.0, 0.78, 0.35)*uLine*(exp(-pow(dl*w*140.0, 2.0))*0.9 + exp(-pow(dl*w*18.0, 2.0))*0.08 + 0.05*smoothstep(0.0, 0.5, dl)*smoothstep(1.6, 0.3, dl));
  }
  gl_FragColor = vec4(c, 1.0);
}`;
const ATMO_V = /* glsl */`varying vec3 vN; varying vec3 vP; void main(){ vN = normalize(position); vP = (modelMatrix*vec4(position, 1.0)).xyz; gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.0); }`;
const ATMO_F = /* glsl */`uniform vec3 uSun; varying vec3 vN; varying vec3 vP;
void main(){ vec3 V = normalize(cameraPosition - vP); float f = pow(clamp(dot(-vN, V)*2.6 + 0.02, 0.0, 1.0), 2.4); float s = smoothstep(-0.5, 0.5, dot(vN, uSun)); vec3 c = mix(vec3(0.03, 0.06, 0.16), vec3(0.28, 0.52, 1.0), s)*f; gl_FragColor = vec4(c*1.25, 1.0); }`;
const STAR_V = /* glsl */`varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix*vec4(mat3(viewMatrix)*position, 1.0); gl_Position = p.xyww; }`;
const STAR_F = /* glsl */`varying vec3 vD; uniform float uTime;
float h3(vec3 p){ p = fract(p*0.3183099 + 0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x + p.y + p.z)); }
void main(){ vec3 d = normalize(vD); vec3 c = vec3(0.002, 0.003, 0.007);
  for (int k = 0; k < 2; k++){ float sc = k == 0 ? 150.0 : 320.0; vec3 q = d*sc; vec3 cell = floor(q); vec3 f = fract(q) - 0.5; float h = h3(cell + float(k)*11.0);
    vec3 off = vec3(h3(cell + 7.1), h3(cell + 3.7), h3(cell + 9.2)) - 0.5; float star = step(0.9, h)*smoothstep(0.2, 0.0, length(f - off*0.55));
    c += mix(vec3(1.0, 0.85, 0.7), vec3(0.75, 0.85, 1.0), h3(cell + 1.3))*star*pow((h - 0.9)/0.1, 2.5)*(k == 0 ? 1.5 : 0.6)*(0.8 + 0.2*sin(uTime*3.0 + h*50.0)); }
  float mw = exp(-pow(dot(d, normalize(vec3(0.35, 0.5, -0.8)))*3.0, 2.0)); c += vec3(0.012, 0.013, 0.02)*mw;
  gl_FragColor = vec4(c, 1.0); }`;

export class Globe {
  constructor({ quality = 2, cities }) {
    this.scene = new THREE.Scene(); this.cities = cities;
    this.uniforms = { uDay: { value: null }, uNight: { value: null }, uSun: { value: new THREE.Vector3(1, 0, 0) }, uLine: { value: 0 }, uMidLon: { value: 0 }, uGlow: { value: 1 }, uTime: { value: 0 } };
    const seg = quality >= 1 ? 160 : 96;
    this.earth = new THREE.Mesh(new THREE.SphereGeometry(1, seg, seg / 2), new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: EARTH_V, fragmentShader: EARTH_F }));
    this.atmo = new THREE.Mesh(new THREE.SphereGeometry(1.045, 96, 48), new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: ATMO_V, fragmentShader: ATMO_F, side: THREE.BackSide, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }));
    this.stars = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 12), new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: STAR_V, fragmentShader: STAR_F, side: THREE.BackSide, depthTest: false, depthWrite: false }));
    this.stars.frustumCulled = false; this.stars.renderOrder = -10;
    this.fw = new Fireworks();
    this.scene.add(this.stars, this.earth, this.atmo, this.fw.points);
    this.loaded = this.loadTextures(quality);
  }
  loadTextures(quality) {
    const L = new THREE.TextureLoader();
    const load = (name) => new Promise((res) => L.load(name, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = THREE.RepeatWrapping; res(t); }, undefined, () => res(null)));
    const set = async (size) => { const [d, n] = await Promise.all([load(`data/earth-day-${size}.jpg`), load(`data/earth-night-${size}.jpg`)]); if (d && n) { this.uniforms.uDay.value = d; this.uniforms.uNight.value = n; } };
    const first = set('4k'); if (quality >= 2) first.then(() => { this.hires = set('8k'); });
    return first;
  }
  setTime(ms, line = 0) {
    sunDir(ms, this.uniforms.uSun.value); this.uniforms.uLine.value = line;
    const d = new Date(ms); const h = d.getUTCHours() + d.getUTCMinutes() / 60 + d.getUTCSeconds() / 3600;
    this.uniforms.uMidLon.value = (-(h - 12) * 15 + 180) * Math.PI / 180;
  }
  // Shells for one city at show time t: bigger cities get more, brighter shells.
  cityShells(city, t, R, n) {
    const out = []; const pals = [['gold', 'silver'], ['red', 'gold'], ['green', 'yellow', 'blue'], ['purple', 'pink', 'turquoise'], ['blue', 'turquoise'], ['orange', 'yellow']];
    const pal = pals[Math.floor(R() * pals.length)];
    for (let i = 0; i < n; i++) {
      const lat = city.la + (R() - 0.5) * 1.2, lon = city.lo + (R() - 0.5) * 1.2 / Math.max(0.3, Math.cos(city.la * Math.PI / 180));
      const up = llToVec(lat, lon, 1); const alt = 1.006 + R() * 0.014;
      const c1 = COLORS[pal[Math.floor(R() * pal.length)]], c2 = R() < 0.5 ? COLORS[pal[Math.floor(R() * pal.length)]] : c1;
      out.push({ t0: t + R() * 1.3 + 0.9, pos: [up.x * alt, up.y * alt, up.z * alt], up: [up.x, up.y, up.z], scale: GS, type: [T.PEONY, T.CHRYS, T.DOUBLE, T.RING, T.PEONY, T.WILLOW][Math.floor(R() * 6)], c1, c2, speed: 70 + R() * 60 + Math.min(40, city.p / 3e5), seed: R(), riseH: 28, riseT: 0.9 });
    }
    return out;
  }
  // The turn of the year as it happened: each city fires when its own clock reaches midnight.
  replaySchedule(duration, seed = 7, top = duration < 20 ? 300 : 520) {
    const R = rng(seed), out = [];
    for (const c of this.cities.slice(0, top)) {
      const mid = NEW_YEAR - c.o * 60000; const t = (mid - YEAR_START) / (YEAR_END - YEAR_START) * duration;
      const n = c.p > 8e6 ? 5 : c.p > 3e6 ? 4 : c.p > 1e6 ? 3 : c.p > 3e5 ? 2 : 1;
      out.push(...this.cityShells(c, t - 0.9, R, n));
    }
    out.sort((a, b) => (a.t0 - a.riseT) - (b.t0 - b.riseT)); return out;
  }
  // After the whole planet is in 2027: fireworks keep going over the night side.
  ambientSchedule(duration, ms, seed = 11, rate = 7) {
    const R = rng(seed), out = []; const sun = sunDir(ms); const v = new THREE.Vector3();
    const night = this.cities.slice(0, 700).filter((c) => llToVec(c.la, c.lo, 1, v).dot(sun) < 0.05);
    const pool = night.length ? night : this.cities.slice(0, 300);
    for (let t = 0; t < duration; t += 1 / rate) { const c = pool[Math.floor(Math.pow(R(), 1.7) * pool.length)]; out.push(...this.cityShells(c, t + R() / rate, R, 1 + (R() < 0.3 ? 1 : 0))); }
    out.sort((a, b) => (a.t0 - a.riseT) - (b.t0 - b.riseT)); return out;
  }
  update(t, camera, viewportH) { this.uniforms.uTime.value = t; this.stars.position.copy(camera.position); this.fw.update(t, camera, viewportH); }
}
