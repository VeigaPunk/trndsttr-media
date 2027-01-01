import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Fireworks, makeShow, digitShells, T, COLORS, LIFE, SHAPE_ROW, rng } from './fireworks.js';
import { LocalWorld, MAXL } from './local.js';
import { Globe, llToVec, vecToLL, YEAR_START, YEAR_END } from './globe.js';
import { PLACES } from './places.js';
import { Sound, shellSound } from './audio.js';
import { CUTS } from './cuts.js';

const qs = new URLSearchParams(location.search);
const CAPTURE = qs.has('capture');
const TOUCH = matchMedia('(pointer: coarse)').matches;
const SMALL = Math.min(screen.width, screen.height) < 700;
const QUALITY = CAPTURE ? 2 : qs.has('q') ? +qs.get('q') : (TOUCH || SMALL || (navigator.hardwareConcurrency || 4) <= 4) ? (SMALL ? 0 : 1) : 2;
let PT = (qs.get('lang') || navigator.language || 'en').toLowerCase().startsWith('pt');
const $ = (id) => document.getElementById(id);
const L = (en, pt) => (PT ? pt : en);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const ease = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
document.body.classList.toggle('capture', CAPTURE); document.body.classList.toggle('touch', TOUCH);

// ---------- renderer ----------
const canvas = $('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: CAPTURE });
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1;
let pixelRatio = CAPTURE ? 1 : Math.min(window.devicePixelRatio || 1, QUALITY >= 2 ? 2 : 1.5);
renderer.setPixelRatio(pixelRatio);
const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: QUALITY >= 1 || CAPTURE ? 4 : 0 });
const composer = new EffectComposer(renderer, target);
const globeCam = new THREE.PerspectiveCamera(36, 1, 0.005, 200);
const localCam = new THREE.PerspectiveCamera(58, 1, 2, 90000);
const localScene = new THREE.Scene();
const renderPass = new RenderPass(localScene, localCam);
const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.95, 0.62, 0.8);
composer.addPass(renderPass); composer.addPass(bloom); composer.addPass(new OutputPass());
let VW = 1, VH = 1;
function resize() {
  VW = CAPTURE ? window.innerWidth : canvas.clientWidth || window.innerWidth; VH = CAPTURE ? window.innerHeight : canvas.clientHeight || window.innerHeight;
  renderer.setPixelRatio(pixelRatio); renderer.setSize(VW, VH, false); composer.setPixelRatio(pixelRatio); composer.setSize(VW, VH);
  globeCam.aspect = localCam.aspect = VW / VH; globeCam.updateProjectionMatrix(); localCam.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

// ---------- world ----------
const cities = await fetch('data/cities.json').then((r) => r.json()).then((a) => a.map((c) => ({ n: c[0], pt: c[1] || c[0], c: c[2], la: c[3], lo: c[4], p: c[5], o: c[6], cap: c[7] })));
cities.push({ n: 'Kiritimati', pt: 'Kiritimati', c: 'Kiribati', la: 1.87, lo: -157.43, p: 350000, o: 840, cap: 0 });
const globe = new Globe({ quality: QUALITY, cities });
const world = new LocalWorld({ quality: QUALITY });
const fw = new Fireworks();
localScene.add(world.group, fw.points);
const sound = new Sound();

const S = {
  mode: 'globe', t: 0, real0: performance.now(),
  g: { lat: 14, lon: (() => { const d = new Date(); return (-(d.getUTCHours() + d.getUTCMinutes() / 60 - 12) * 15 + 180 - 35 + 540) % 360 - 180; })(), dist: 3.3, vlat: 0, vlon: 0.8, auto: true, utc: Date.now(), line: 0, schedule: null, showT0: 0, replay: null },
  place: null, show: null, showT0: 0, base: 0,
  cam: { pos: new THREE.Vector3(0, 400, 900), yaw: 0, pitch: -0.1, auto: true, ang0: 0, autoT0: 0, walk: false },
  fadeT: 0, trans: null, exposure: 1,
};
const keys = new Set();

function globeFit() { return VW / VH < 1 ? 1 + (VH / VW - 1) * 0.75 : 1; }
function placeGlobeCam(g, fov = 36) {
  globeCam.fov = fov; globeCam.near = Math.max(0.0005, (g.dist - 1) * 0.2); globeCam.far = g.dist + 3; globeCam.updateProjectionMatrix();
  llToVec(g.lat, g.lon, g.dist * (g.noFit ? 1 : globeFit()), globeCam.position);
  if (g.look) { globeCam.up.copy(llToVec(g.lat, g.lon, 1)); globeCam.lookAt(llToVec(g.look[0], g.look[1], 1)); } else { globeCam.up.set(0, 1, 0); globeCam.lookAt(0, 0, 0); }
}

// ---------- local place ----------
function placeOf(p) {
  if (typeof p === 'string') return { key: p, ...PLACES[p] };
  return { heading: 20, radius: 1400, height: 360, ...p };
}
function sitesFor(pl) {
  let pts;
  if (pl.sites) pts = pl.sites.map(([la, lo]) => world.fromLatLon(la, lo));
  else { const R = rng(Math.floor((pl.lat + 90) * 1000) * 7919 + Math.floor((pl.lon + 180) * 1000)); pts = Array.from({ length: 6 }, (_, i) => { const a = i / 6 * Math.PI * 2 + R(), r = 280 + R() * 520; return [Math.sin(a) * r, Math.cos(a) * r]; }); }
  return pts.map(([x, z]) => ({ x, y: Math.max(0, world.heightAt(x, z)), z }));
}
function buildShow(pl, opts = {}) {
  const sites = opts.sites ? opts.sites.map(([x, z]) => ({ x, y: Math.max(0, world.heightAt(x, z)), z })) : sitesFor(pl);
  S.base = Math.max(0, world.heightAt(0, 0));
  const seed = opts.seed || (Math.floor(Math.abs(pl.lat * 977 + pl.lon * 613)) + 3);
  S.show = makeShow({ seed, sites, from: 0, to: opts.to || 1500, rate: opts.rate || 0.62, finale: opts.finale || 0, alt: opts.alt || [170, 330], power: opts.power || [105, 180], palette: opts.palette || null });
  S.sites = sites;
  if (opts.digits) for (const d of opts.digits) S.show.push(...digitShells({ ...d, center: [d.center[0], S.base + d.center[1], d.center[2]] }));
  S.show.sort((a, b) => (a.t0 - a.riseT) - (b.t0 - b.riseT));
}
function orbitCam(pl, t) {
  const a = (pl.heading * Math.PI / 180) + (t - S.cam.autoT0) * 0.028;
  const r = pl.radius * (VW / VH < 1 ? 1.25 : 1);
  S.cam.pos.set(Math.sin(a) * r, 0, Math.cos(a) * r);
  const g = Math.max(world.heightAt(S.cam.pos.x, S.cam.pos.z), S.base);
  S.cam.pos.y = g + pl.height;
  localCam.position.copy(S.cam.pos); localCam.up.set(0, 1, 0); localCam.lookAt(0, S.base + 170, 0);
  const e = new THREE.Euler().setFromQuaternion(localCam.quaternion, 'YXZ'); S.cam.yaw = e.y; S.cam.pitch = e.x;
}
function launchAt(x, z, kind) {
  const ts = S.t - S.showT0; const R = Math.random; const y = Math.max(0, world.heightAt(x, z));
  const names = Object.keys(COLORS); const c1 = COLORS[names[Math.floor(R() * names.length)]], c2 = R() < 0.5 ? COLORS[names[Math.floor(R() * names.length)]] : c1;
  const h = 150 + R() * 130; const type = kind ?? [T.PEONY, T.CHRYS, T.DOUBLE, T.RING, T.PALM, T.WILLOW, T.STROBE, T.SHAPE][Math.floor(R() * 8)];
  const sh = { t0: ts + 1.7, pos: [x, y + h, z], type, c1, c2, speed: 110 + R() * 60, seed: R(), riseH: h, riseT: 1.7 };
  if (type === T.SHAPE) { sh.shape = SHAPE_ROW.heart; sh.c2 = sh.c1; sh.speed = 95; }
  fw.add(sh);
}
function fireDigits() {
  const ts = S.t - S.showT0; const f = new THREE.Vector3(); localCam.getWorldDirection(f); f.y = 0; f.normalize();
  const c = localCam.position.clone().addScaledVector(f, 900); const right = [-f.z, 0, f.x];
  const gy = Math.max(world.heightAt(c.x, c.z), 0, localCam.position.y - 250);
  for (const sh of digitShells({ t0: ts + 2.2, center: [c.x, gy + 300, c.z], right, spacing: 150 })) fw.add(sh);
}
function fireFinale() {
  const ts = S.t - S.showT0;
  for (let i = 0; i < 26; i++) { const s = S.sites[i % S.sites.length]; const h = 160 + Math.random() * 160; fw.add({ t0: ts + 1.6 + i * 0.16, pos: [s.x + (Math.random() - 0.5) * 160, s.y + h, s.z + (Math.random() - 0.5) * 160], type: [T.WILLOW, T.CHRYS, T.STROBE, T.PALM][i % 4], c1: COLORS.gold, c2: i % 3 ? COLORS.gold : COLORS.silver, speed: 120 + Math.random() * 60, seed: Math.random(), riseH: h, riseT: 1.6 }); }
}

// ---------- transitions ----------
function setMode(m) { S.mode = m; document.body.classList.toggle('globe', m === 'globe' || m === 'dive'); document.body.classList.toggle('local', m === 'local'); }
function dive(p) {
  if (S.mode !== 'globe') return;
  const pl = placeOf(p); S.place = pl; S.g.auto = false; stopReplay(); hideHere();
  world.setOrigin(pl.lat, pl.lon); world.update(new THREE.Vector3(0, 400, 0));
  S.trans = { kind: 'dive', t0: S.t, from: { lat: S.g.lat, lon: S.g.lon, dist: S.g.dist }, ready: false };
  setMode('dive'); document.body.classList.add('touched');
  $('placeName').textContent = PT && pl.pt ? pl.pt : pl.name; $('placeSub').textContent = '';
  if (history.replaceState) history.replaceState(null, '', pl.key ? `?p=${pl.key}` : `?ll=${pl.lat.toFixed(4)},${pl.lon.toFixed(4)}${pl.name ? '&n=' + encodeURIComponent(pl.name) : ''}`);
}
function rise() {
  if (S.mode !== 'local') return;
  S.trans = { kind: 'rise', t0: S.t }; S.g.lat = S.place.lat; S.g.lon = S.place.lon; S.g.dist = 1.5; S.g.auto = false;
  if (history.replaceState) history.replaceState(null, '', location.pathname);
}
function stepTransition() {
  const tr = S.trans; if (!tr) return;
  const a = S.t - tr.t0;
  if (tr.kind === 'dive') {
    const u = ease(a / 2.0); let dl = S.place.lon - tr.from.lon; dl = ((dl + 540) % 360) - 180;
    S.g.lat = tr.from.lat + (S.place.lat - tr.from.lat) * u; S.g.lon = tr.from.lon + dl * u; S.g.dist = 1 + (tr.from.dist - 1) * Math.pow(1 - u, 2.2) + 0.012;
    S.exposure = 1 - ease((a - 1.5) / 0.5);
    const ok = world.hasGround(0, 0) && (world.pending < 6 || a > 9);
    $('loading').classList.toggle('on', a > 2.4 && !ok);
    if (a >= 2.0 && ok) {
      buildShow(S.place); S.showT0 = S.t - 6; fw.clear(); fw.sync(S.show, 6);
      S.cam.auto = true; S.cam.autoT0 = S.t; S.cam.walk = false; $('walk').classList.remove('on');
      setMode('local'); S.trans = { kind: 'arrive', t0: S.t }; $('loading').classList.remove('on');
      hint(L(TOUCH ? 'Drag to look · tap to launch a shell' : 'Drag to look · W A S D to fly · click to launch a shell', TOUCH ? 'Arraste para olhar · toque para soltar um fogo' : 'Arraste para olhar · W A S D para voar · clique para soltar um fogo'));
    }
  } else if (tr.kind === 'arrive') { S.exposure = ease(a / 1.2); if (a > 1.2) S.trans = null; }
  else if (tr.kind === 'rise') {
    S.exposure = 1 - ease(a / 0.6);
    if (a > 0.6) { setMode('globe'); S.trans = { kind: 'risen', t0: S.t }; S.g.dist = 1.25; startAmbient(); }
  } else if (tr.kind === 'risen') { S.exposure = ease(a / 0.8); S.g.dist = 1.25 + (3.3 - 1.25) * ease(a / 2.2); if (a > 2.2) { S.trans = null; S.g.auto = true; } }
}

// ---------- globe shows ----------
function startAmbient() { S.g.replay = null; S.g.line = 0; S.g.schedule = globe.ambientSchedule(1200, S.g.utc, 11 + Math.floor(S.t)); S.g.showT0 = S.t; document.body.classList.remove('replaying'); }
const REPLAY_LEN = 40;
function startReplay() {
  S.g.replay = { t0: S.t }; S.g.schedule = globe.replaySchedule(REPLAY_LEN); S.g.showT0 = S.t; S.g.auto = false; hideHere();
  document.body.classList.add('replaying', 'touched');
}
function stopReplay() { if (S.g.replay) { S.g.utc = Date.now(); startAmbient(); } }
const fmtClock = (ms) => { const d = new Date(ms); const p = (n) => String(n).padStart(2, '0'); return `${p(d.getUTCDate())} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()]} · ${p(d.getUTCHours())}:${p(d.getUTCMinutes())} UTC`; };
const byMidnight = [...cities].sort((a, b) => b.o - a.o);
function replayInfo(u) {
  const ms = YEAR_START + (YEAR_END - YEAR_START) * u; const off = (Date.UTC(2027, 0, 1) - ms) / 60000; // zones with offset >= off are in 2027
  let latest = null, n = 0; for (const c of byMidnight) { if (c.o >= off) { n++; if (!latest || c.o < latest.o || (c.o === latest.o && c.p > latest.p)) latest = c; } else break; }
  return { ms, latest, n, off };
}
function stepGlobe(dt) {
  const g = S.g;
  if (g.replay) {
    const u = (S.t - g.replay.t0) / REPLAY_LEN; const info = replayInfo(clamp(u, 0, 1));
    g.utc = info.ms; g.line = Math.min(1, u * 8) * Math.min(1, (1.04 - u) * 12);
    // ride just ahead of the midnight line
    const mid = -(((info.ms / 3600000) % 24) - 12) * 15 + 180; let dl = ((mid - 18) - g.lon); dl = ((dl + 540) % 360) - 180;
    g.lon += dl * Math.min(1, dt * 2.5); g.lat += (12 - g.lat) * Math.min(1, dt * 1.5); g.dist += (3.1 - g.dist) * Math.min(1, dt * 1.5);
    $('tlClock').textContent = fmtClock(info.ms); $('tlBar').firstElementChild.style.width = (clamp(u, 0, 1) * 100).toFixed(1) + '%';
    if (info.latest) $('tlCity').textContent = `2027 · ${PT ? info.latest.pt : info.latest.n}` + (info.n > 1 ? L(` and ${info.n - 1} more cities`, ` e mais ${info.n - 1} cidades`) : '');
    if (u > 1.06) stopReplay();
  } else if (!CAPTURE) {
    g.utc = Date.now();
    if (g.auto) g.lon += dt * 1.6;
  }
}

// ---------- input ----------
let drag = null; const pointers = new Map(); let pinch = 0;
function userTook() { if (S.mode === 'local' && S.cam.auto) { S.cam.auto = false; } S.g.auto = false; document.body.classList.add('touched'); if (!sound.ctx && soundWanted) sound.enable(); }
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId); pointers.set(e.pointerId, [e.clientX, e.clientY]);
  drag = { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, moved: false, t: performance.now() };
  if (pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
  if (!sound.ctx && soundWanted) sound.enable();
});
canvas.addEventListener('pointermove', (e) => {
  if (!pointers.has(e.pointerId)) return; pointers.set(e.pointerId, [e.clientX, e.clientY]);
  if (pointers.size === 2) {
    const [a, b] = [...pointers.values()]; const d = Math.hypot(a[0] - b[0], a[1] - b[1]); const k = d / (pinch || d); pinch = d; userTook();
    if (S.mode === 'globe') S.g.dist = clamp(1 + (S.g.dist - 1) / k, 1.12, 6); else if (S.mode === 'local') moveLocal((k - 1) * 900, 0, 0);
    if (drag) drag.moved = true; return;
  }
  if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY;
  if (Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) > 6) drag.moved = true;
  if (!drag.moved) return; userTook();
  if (S.mode === 'globe' && !S.g.replay) { const k = (S.g.dist - 1) * 0.11 + 0.01; S.g.lon -= dx * k; S.g.lat = clamp(S.g.lat + dy * k, -85, 85); hideHere(); }
  else if (S.mode === 'local') { S.cam.yaw -= dx * 0.0032; S.cam.pitch = clamp(S.cam.pitch - dy * 0.0032, -1.5, 1.5); }
});
const endPointer = (e) => {
  pointers.delete(e.pointerId);
  if (drag && !drag.moved && performance.now() - drag.t < 500 && pointers.size === 0) click(e.clientX, e.clientY);
  if (pointers.size === 0) drag = null;
};
canvas.addEventListener('pointerup', endPointer); canvas.addEventListener('pointercancel', endPointer);
canvas.addEventListener('wheel', (e) => { e.preventDefault(); userTook(); if (S.mode === 'globe') S.g.dist = clamp(1 + (S.g.dist - 1) * Math.exp(e.deltaY * 0.0012), 1.12, 6); else if (S.mode === 'local') moveLocal(-e.deltaY * 1.2, 0, 0); }, { passive: false });
window.addEventListener('keydown', (e) => { if (e.target.tagName === 'INPUT') return; keys.add(e.code); if (S.mode === 'local' && /^(Key[WASDQE]|Arrow)/.test(e.code)) userTook(); if (e.code === 'Escape') rise(); });
window.addEventListener('keyup', (e) => keys.delete(e.code));
const ray = new THREE.Raycaster();
function click(x, y) {
  const ndc = new THREE.Vector2(x / VW * 2 - 1, -(y / VH) * 2 + 1);
  if (S.mode === 'globe') {
    if (S.g.replay) { stopReplay(); return; }
    ray.setFromCamera(ndc, globeCam); const hit = new THREE.Vector3();
    if (!ray.ray.intersectSphere(new THREE.Sphere(new THREE.Vector3(), 1), hit)) return;
    const [lat, lon] = vecToLL(hit); S.g.auto = false; document.body.classList.add('touched');
    const R = rng(Math.floor(performance.now())); for (const sh of globe.cityShells({ la: lat, lo: lon, p: 5e6 }, S.t - S.g.showT0 - 0.6, R, 3)) globe.fw.add(sh);
    let best = null, bd = 1e9; for (const c of cities) { const d = (c.la - lat) ** 2 + ((c.lo - lon) * Math.cos(lat * Math.PI / 180)) ** 2; if (d < bd) { bd = d; best = c; } }
    const near = bd < 2.2 ? best : null;
    showHere(near ? { lat: near.la, lon: near.lo, name: near.n, pt: near.pt } : { lat, lon, name: `${Math.abs(lat).toFixed(2)}°${lat < 0 ? 'S' : 'N'} ${Math.abs(lon).toFixed(2)}°${lon < 0 ? 'W' : 'E'}` }, hit);
  } else if (S.mode === 'local') {
    ray.setFromCamera(ndc, localCam); const o = ray.ray.origin, d = ray.ray.direction; const p = new THREE.Vector3(); let found = false;
    for (let s = 20; s < 9000; s += Math.max(15, s * 0.03)) { p.copy(o).addScaledVector(d, s); if (p.y <= Math.max(0, world.heightAt(p.x, p.z)) + 1) { found = true; break; } }
    if (!found) { p.copy(o).addScaledVector(d, 900); }
    launchAt(p.x, p.z); userTook();
  }
}
let here = null;
function showHere(pl, v) { here = { pl, v: v.clone() }; $('hereBtn').textContent = L('Land in ', 'Pousar em ') + (PT && pl.pt ? pl.pt : pl.name) + ' ↓'; $('here').style.display = 'block'; }
function hideHere() { here = null; $('here').style.display = 'none'; }
$('hereBtn').onclick = () => here && dive(here.pl);
function moveLocal(f, r, u) {
  const c = S.cam; const cy = Math.cos(c.yaw), sy = Math.sin(c.yaw), cp = Math.cos(c.pitch), sp = Math.sin(c.pitch);
  c.pos.x += -sy * cp * f + cy * r; c.pos.z += -cy * cp * f - sy * r; c.pos.y += (c.walk ? 0 : sp * f) + u;
}
function stepLocal(dt) {
  const c = S.cam;
  if (c.auto) { orbitCam(S.place, S.t); return; }
  const agl = c.pos.y - Math.max(0, world.heightAt(c.pos.x, c.pos.z));
  const sp = (c.walk ? 7 : clamp(agl * 0.9, 40, 900)) * (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 3 : 1) * dt;
  const f = (keys.has('KeyW') || keys.has('ArrowUp') || padDir > 0 ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') || padDir < 0 ? 1 : 0);
  const r = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
  const u = (keys.has('KeyE') || keys.has('Space') ? 1 : 0) - (keys.has('KeyQ') ? 1 : 0);
  moveLocal(f * sp, r * sp, u * sp);
  const ground = Math.max(0, world.heightAt(c.pos.x, c.pos.z));
  if (c.walk) c.pos.y += (ground + 1.8 - c.pos.y) * Math.min(1, dt * 10); else c.pos.y = clamp(c.pos.y, ground + 3, 12000);
  localCam.position.copy(c.pos); localCam.quaternion.setFromEuler(new THREE.Euler(c.pitch, c.yaw, 0, 'YXZ'));
}
let padDir = 0;
for (const [id, d] of [['fwd', 1], ['back', -1]]) { const b = $(id); b.addEventListener('pointerdown', (e) => { padDir = d; userTook(); b.setPointerCapture(e.pointerId); }); b.addEventListener('pointerup', () => { padDir = 0; }); b.addEventListener('pointercancel', () => { padDir = 0; }); }

// ---------- UI ----------
let soundWanted = !CAPTURE; let hintTimer = 0;
function hint(text) { const h = $('hint'); h.textContent = text; h.classList.add('on'); clearTimeout(hintTimer); hintTimer = setTimeout(() => h.classList.remove('on'), 7000); }
function applyLang() {
  document.documentElement.lang = PT ? 'pt-BR' : 'en';
  document.querySelectorAll('[data-en]').forEach((el) => { el.textContent = PT ? el.dataset.pt : el.dataset.en; });
  $('q').placeholder = L('Any city, street or mountain…', 'Qualquer cidade, rua ou montanha…'); $('lang').textContent = PT ? 'EN' : 'PT';
  const chips = $('chips'); chips.innerHTML = '';
  for (const k of ['rio', 'nyc', 'paris', 'sydney', 'tokyo', 'london', 'dubai', 'saopaulo', 'hongkong']) { const b = document.createElement('button'); b.textContent = PT && k === 'nyc' ? 'Nova York' : PT && k === 'london' ? 'Londres' : PT && k === 'tokyo' ? 'Tóquio' : PLACES[k].name; b.onclick = () => dive(k); chips.appendChild(b); }
}
applyLang();
$('lang').onclick = () => { PT = !PT; applyLang(); };
$('sound').onclick = () => { soundWanted = !soundWanted; if (soundWanted) sound.enable(); else sound.disable(); $('sound').classList.toggle('off', !soundWanted); };
$('info').onclick = () => $('about').showModal();
$('replay').onclick = () => startReplay();
$('random').onclick = () => { const c = cities[Math.floor(Math.random() * 400)]; dive({ lat: c.la, lon: c.lo, name: c.n, pt: c.pt }); };
$('toGlobe').onclick = () => rise();
$('walk').onclick = () => { const c = S.cam; c.walk = !c.walk; c.auto = false; $('walk').classList.toggle('on', c.walk); if (c.walk) { c.pitch = 0.25; hint(L('Walking. Look up.', 'A pé. Olhe para cima.')); } else c.pos.y += 120; };
$('digits').onclick = () => fireDigits();
$('finale').onclick = () => fireFinale();
const norm = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
$('search').addEventListener('submit', async (e) => {
  e.preventDefault(); const q = norm($('q').value); if (!q) return; $('q').blur();
  const hit = cities.find((c) => norm(c.n) === q || norm(c.pt) === q) || (q.length > 3 && cities.find((c) => norm(c.n).startsWith(q) || norm(c.pt).startsWith(q)));
  if (hit && !/[,\d]/.test(q)) { dive({ lat: hit.la, lon: hit.lo, name: hit.n, pt: hit.pt }); return; }
  try {
    $('loading').classList.add('on');
    const r = await fetch('https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=' + encodeURIComponent($('q').value)).then((x) => x.json());
    $('loading').classList.remove('on');
    if (r[0]) dive({ lat: +r[0].lat, lon: +r[0].lon, name: (r[0].name || r[0].display_name.split(',')[0]) }); else hint(L('No place found with that name.', 'Nenhum lugar encontrado com esse nome.'));
  } catch (err) { $('loading').classList.remove('on'); hint(L('The place search did not answer. Try a big city or tap the globe.', 'A busca não respondeu. Tente uma cidade grande ou toque no globo.')); }
});
let statusT = 0;
function status() {
  if (S.t - statusT < 0.5) return; statusT = S.t;
  if (S.mode === 'local') { const [la, lo] = world.toLatLon(S.cam.pos.x, S.cam.pos.z); $('placeSub').textContent = `${Math.abs(la).toFixed(4)}°${la < 0 ? 'S' : 'N'}  ${Math.abs(lo).toFixed(4)}°${lo < 0 ? 'W' : 'E'}  ·  ${world.stats.buildings.toLocaleString(PT ? 'pt-BR' : 'en-US')} ${L('buildings', 'prédios')}` + (world.pending ? L('  ·  loading…', '  ·  carregando…') : ''); $('status').textContent = L('00:00 local time', '00:00 hora local'); }
  else if (!S.g.replay) $('status').textContent = fmtClock(S.g.utc);
  else $('status').textContent = '';
}

// ---------- frame ----------
function render() {
  const local = S.mode === 'local' || S.mode === 'rise';
  renderer.toneMappingExposure = Math.max(0.0001, S.exposure);
  if (local) {
    const ts = S.t - S.showT0;
    if (S.show) fw.sync(S.show, ts);
    fw.update(ts, localCam, VH * pixelRatio); fw.lights(ts, world.lightPos, world.lightCol, MAXL);
    world.uniforms.uTime.value = S.t; world.update(localCam.position);
    const agl = localCam.position.y - Math.max(0, world.heightAt(localCam.position.x, localCam.position.z));
    localCam.near = clamp(agl * 0.08, 0.6, 40); localCam.far = 90000; localCam.updateProjectionMatrix();
    renderPass.scene = localScene; renderPass.camera = localCam; bloom.strength = 0.95; bloom.threshold = 0.8; bloom.radius = 0.62;
  } else {
    const ts = S.t - S.g.showT0;
    if (S.g.schedule) globe.fw.sync(S.g.schedule, ts);
    globe.setTime(S.g.utc, S.g.line); globe.update(ts, globeCam, VH * pixelRatio);
    renderPass.scene = globe.scene; renderPass.camera = globeCam; bloom.strength = 0.8; bloom.threshold = 0.82; bloom.radius = 0.5;
  }
  composer.render();
}
let last = performance.now(); let slow = 0;
function loop(now) {
  requestAnimationFrame(loop);
  const dt = Math.min(0.1, (now - last) / 1000); last = now; S.t = (now - S.real0) / 1000;
  stepTransition();
  if (S.mode === 'local' || (S.trans && S.trans.kind === 'rise')) { stepLocal(dt); if (S.trans && S.trans.kind === 'rise') { S.cam.pos.y += dt * (300 + (S.t - S.trans.t0) * 4000); localCam.position.copy(S.cam.pos); } sound.tick(fw.shells, S.t - S.showT0, localCam.position); }
  else { stepGlobe(dt); placeGlobeCam(S.g); if (here) { const v = here.v.clone().project(globeCam); const vis = here.v.clone().sub(globeCam.position).dot(here.v) < 0; $('here').style.display = vis ? 'block' : 'none'; $('here').style.left = ((v.x + 1) / 2 * VW) + 'px'; $('here').style.top = ((1 - v.y) / 2 * VH) + 'px'; } }
  render(); status();
  // keep it smooth on weak GPUs: trade resolution for frame rate
  if (dt > 0.045) slow++; else slow = Math.max(0, slow - 1);
  if (slow > 40 && pixelRatio > 0.75) { pixelRatio = Math.max(0.75, pixelRatio * 0.8); slow = 0; resize(); }
}

// ---------- films: every frame is drawn for an exact time, after its map tiles have arrived ----------
const tilesIdle = () => new Promise((res) => { const go = () => (world.pending === 0 ? res() : setTimeout(go, 30)); go(); });
let capPlace = null, capShowKey = '', capGlobeKey = '';
async function captureFrame(cutName, t) {
  const shot = CUTS[cutName].at(t, { aspect: VW / VH, world, cities, llToVec });
  S.t = t; S.exposure = shot.exposure ?? 1;
  if (shot.mode === 'local') {
    const pl = placeOf(shot.place); const key = pl.lat + ',' + pl.lon;
    if (capPlace !== key) { capPlace = key; capShowKey = ''; S.place = pl; world.setOrigin(pl.lat, pl.lon); world.update(new THREE.Vector3(0, 300, 0)); await tilesIdle(); }
    const sk = key + JSON.stringify(shot.show || {}); if (capShowKey !== sk) { capShowKey = sk; buildShow(pl, shot.show || {}); fw.clear(); fw.schedule = null; }
    S.mode = 'local'; S.showT0 = t - shot.showT;
    const c = shot.cam; localCam.fov = c.fov || 58; localCam.position.set(c.pos[0], S.base + c.pos[1], c.pos[2]);
    if (c.ground) localCam.position.y = Math.max(0, world.heightAt(c.pos[0], c.pos[2])) + c.pos[1];
    localCam.up.set(0, 1, 0); localCam.lookAt(c.look[0], S.base + c.look[1], c.look[2]); if (c.roll) localCam.rotateZ(c.roll);
    world.update(localCam.position); await tilesIdle();
  } else {
    S.mode = 'globe'; const g = S.g; g.utc = shot.utc; g.line = shot.line || 0; g.showT0 = t - shot.showT;
    const gk = shot.schedule + '/' + (shot.seed || 0); if (capGlobeKey !== gk) { capGlobeKey = gk; g.schedule = shot.schedule === 'replay' ? globe.replaySchedule(shot.replayLen || REPLAY_LEN) : globe.ambientSchedule(200, shot.ambientUtc || shot.utc, shot.seed || 11, shot.rate || 7); globe.fw.schedule = null; }
    await globe.loaded; if (globe.hires) await globe.hires;
    placeGlobeCam({ ...shot.cam, noFit: true }, shot.cam.fov || 36);
  }
  render();
  if (shot.mode === 'local') { const pl = S.place; $('placeName').textContent = (shot.lang === 'pt' && pl.pt) || pl.name; const [la, lo] = world.toLatLon(localCam.position.x, localCam.position.z); $('placeSub').textContent = `${Math.abs(la).toFixed(4)}°${la < 0 ? 'S' : 'N'}  ${Math.abs(lo).toFixed(4)}°${lo < 0 ? 'W' : 'E'}  ·  ${world.stats.buildings.toLocaleString('en-US')} ${shot.lang === 'pt' ? 'prédios' : 'buildings'}`; }
  document.body.classList.toggle('local', shot.mode === 'local' && shot.hud !== false); document.body.classList.toggle('replaying', !!shot.clock);
  if (shot.clock) { $('tlClock').textContent = fmtClock(shot.utc); $('tlBar').firstElementChild.style.width = (shot.clock.u * 100).toFixed(1) + '%'; const info = replayInfo(shot.clock.u); $('tlCity').textContent = info.latest ? `2027 · ${info.latest.n}` + (info.n > 1 ? ` + ${info.n - 1}` : '') : ''; }
  return shot.meta || null;
}
// Where and when every shell of a film is heard, for the offline sound mix.
async function soundEvents(cutName, fps = 30) {
  const cut = CUTS[cutName]; const out = []; const seen = new Set(); let key = '';
  for (let f = 0; f < cut.length * fps; f += 3) {
    const t = f / fps; const shot = cut.at(t, { aspect: VW / VH, world, cities, llToVec });
    if (shot.mode !== 'local') { key = ''; continue; }
    await captureFrame(cutName, t);
    const k = S.place.lat + '/' + JSON.stringify(shot.show || {}); if (k !== key) { key = k; seen.clear(); }
    const ts = shot.showT;
    for (let i = 0; i < S.show.length; i++) { const sh = S.show[i]; if (seen.has(i) || sh.t0 > ts + 0.1 || sh.t0 < ts - 0.5) continue; seen.add(i);
      const d = Math.hypot(sh.pos[0] - localCam.position.x, sh.pos[1] - localCam.position.y, sh.pos[2] - localCam.position.z); const p = shellSound(sh, d);
      out.push({ t: +(t + (sh.t0 - ts) + p.delay).toFixed(3), gain: +p.gain.toFixed(3), size: +p.size.toFixed(2), crackle: p.crackle, far: +p.far.toFixed(2), seed: Math.floor((sh.seed || 0) * 1000), pan: 0 }); }
  }
  return out;
}
window.__virada = { S, world, globe, fw, captureFrame, soundEvents, CUTS, localCam, globeCam };

// ---------- start ----------
resize(); setMode('globe');
if (!CAPTURE) {
  startAmbient();
  const p = qs.get('p'), ll = qs.get('ll');
  globe.loaded.then(() => {
    requestAnimationFrame(loop);
    if (p && PLACES[p]) setTimeout(() => dive(p), 600);
    else if (ll) { const [la, lo] = ll.split(',').map(Number); if (isFinite(la) && isFinite(lo)) setTimeout(() => dive({ lat: la, lon: lo, name: qs.get('n') || `${la.toFixed(2)}, ${lo.toFixed(2)}` }), 600); }
  });
} else { await globe.loaded; window.__virada.captureReady = true; }
