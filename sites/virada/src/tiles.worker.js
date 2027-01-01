// Fetches and decodes map tiles off the main thread.
// Terrain: Mapzen "terrarium" elevation tiles (AWS Open Data). Vectors: OpenStreetMap data as
// OpenMapTiles-schema tiles from OpenFreeMap. Everything is turned into typed arrays in a local
// tangent frame (x east, y up, z south, metres) and transferred to the page.
import earcut from '../vendor/earcut.js';

const TERRAIN_URL = 'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png';
const TILEJSON = 'https://tiles.openfreemap.org/planet';
const TZ = 13; // terrain zoom
const FZ = 12; // zoom of the tiles that carry water
const N = 256;

let vectorTemplate = null;
let vectorReady = null;
function vectorUrl(z, x, y) {
  if (!vectorReady) {
    vectorReady = fetch(TILEJSON).then((r) => r.json()).then((j) => { vectorTemplate = j.tiles[0]; })
      .catch(() => { vectorTemplate = 'https://tiles.openfreemap.org/planet/latest/{z}/{x}/{y}.pbf'; });
  }
  return vectorReady.then(() => vectorTemplate.replace('{z}', z).replace('{x}', x).replace('{y}', y));
}

// ---------- terrain ----------
const rawCache = new Map(); // key -> Promise<Float32Array 256*256>
const gridCache = new Map(); // key -> Promise<Float32Array 257*257>
function lru(map, key, max) {
  if (map.size > max) { const first = map.keys().next().value; if (first !== key) map.delete(first); }
}
async function decodeTerrain(z, x, y) {
  const n = 1 << z;
  const out = new Float32Array(N * N);
  if (y < 0 || y >= n) return out;
  x = ((x % n) + n) % n;
  try {
    const res = await fetch(TERRAIN_URL.replace('{z}', z).replace('{x}', x).replace('{y}', y));
    if (!res.ok) return out;
    const bmp = await createImageBitmap(await res.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    const cv = new OffscreenCanvas(N, N);
    const cx = cv.getContext('2d', { willReadFrequently: true });
    cx.drawImage(bmp, 0, 0);
    const d = cx.getImageData(0, 0, N, N).data;
    for (let i = 0, j = 0; i < N * N; i++, j += 4) out[i] = d[j] * 256 + d[j + 1] + d[j + 2] / 256 - 32768;
  } catch (e) { /* flat */ }
  return out;
}
function raw(z, x, y) {
  const k = z + '/' + x + '/' + y;
  let p = rawCache.get(k);
  if (!p) { p = decodeTerrain(z, x, y); rawCache.set(k, p); lru(rawCache, k, 160); }
  return p;
}
// 257x257 grid: sample (i,j) sits on the tile's pixel corner, so neighbours share their edge.
function grid(x, y) {
  const k = x + '/' + y;
  let p = gridCache.get(k);
  if (!p) {
    p = Promise.all([raw(TZ, x, y), raw(TZ, x + 1, y), raw(TZ, x, y + 1), raw(TZ, x + 1, y + 1)]).then(([a, b, c, d]) => {
      const g = new Float32Array(257 * 257);
      for (let j = 0; j < 256; j++) {
        for (let i = 0; i < 256; i++) g[j * 257 + i] = a[j * 256 + i];
        g[j * 257 + 256] = b[j * 256];
      }
      for (let i = 0; i < 256; i++) g[256 * 257 + i] = c[i];
      g[256 * 257 + 256] = d[0];
      return g;
    });
    gridCache.set(k, p); lru(gridCache, k, 120);
  }
  return p;
}
// A sampler over a set of preloaded grids; coordinates in mercator [0,1].
async function sampler(mx0, my0, mx1, my1) {
  const s = 1 << TZ;
  const x0 = Math.floor(mx0 * s), x1 = Math.floor(mx1 * s), y0 = Math.floor(my0 * s), y1 = Math.floor(my1 * s);
  const jobs = [];
  const grids = new Map();
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) jobs.push(grid(x, y).then((g) => grids.set(x + '/' + y, g)));
  await Promise.all(jobs);
  return (mx, my) => {
    let fx = mx * s, fy = my * s;
    let tx = Math.min(x1, Math.max(x0, Math.floor(fx))), ty = Math.min(y1, Math.max(y0, Math.floor(fy)));
    const g = grids.get(tx + '/' + ty);
    let u = Math.min(255.999, Math.max(0, (fx - tx) * 256)), v = Math.min(255.999, Math.max(0, (fy - ty) * 256));
    const i = u | 0, j = v | 0; u -= i; v -= j;
    const o = j * 257 + i;
    return (g[o] * (1 - u) + g[o + 1] * u) * (1 - v) + (g[o + 257] * (1 - u) + g[o + 258] * u) * v;
  };
}

// Elevation data is unreliable at the coast (bathymetry is blended in with positive values), so the
// sea comes from OpenStreetMap: ocean polygons of the parent vector tile are rasterised onto the grid.
const oceanCache = new Map();
function oceanRings(px, py) {
  const k = px + '/' + py; let p = oceanCache.get(k);
  if (!p) {
    p = vectorUrl(FZ, px, py).then((u) => fetch(u)).then((r) => (r.ok ? r.arrayBuffer() : null)).then((buf) => {
      if (!buf) return null; const L = parseTile(buf).water; if (!L) return { extent: 4096, rings: [] };
      const rings = []; for (const F of L.features) { const f = readFeature(L, F); if (f.type === 3 && f.props.class === 'ocean') rings.push(...f.rings); }
      return { extent: L.extent, rings };
    }).catch(() => null);
    oceanCache.set(k, p); lru(oceanCache, k, 40);
  }
  return p;
}
async function oceanMask(x, y) {
  const o = await oceanRings(x >> 1, y >> 1); if (!o || !o.rings.length) return null;
  const cv = new OffscreenCanvas(257, 257); const cx = cv.getContext('2d', { willReadFrequently: true });
  const k = 512 / o.extent, ox = (x & 1) * 256, oy = (y & 1) * 256;
  cx.fillStyle = '#fff'; cx.beginPath();
  for (const r of o.rings) { for (let i = 0; i < r.length; i += 2) { const px = r[i] * k - ox + 0.5, py = r[i + 1] * k - oy + 0.5; if (i === 0) cx.moveTo(px, py); else cx.lineTo(px, py); } cx.closePath(); }
  cx.fill('evenodd');
  const d = cx.getImageData(0, 0, 257, 257).data; const m = new Uint8Array(257 * 257); let any = 0;
  for (let i = 0; i < m.length; i++) { m[i] = d[i * 4 + 3]; any |= m[i]; }
  return any ? m : null;
}

async function terrainJob(m) {
  const { x, y, proj, step } = m;
  const [g0, mask] = await Promise.all([grid(x, y), oceanMask(x, y)]);
  const g = g0.slice();
  if (mask) for (let i = 0; i < g.length; i++) { if (mask[i]) { const a = mask[i] / 255; g[i] = g[i] * (1 - a) + Math.min(g[i], -4) * a; } }
  const s = 1 << TZ;
  const n = 256 / step + 1;
  const skirt = 4 * n;
  const pos = new Float32Array((n * n + skirt) * 3);
  const nor = new Float32Array((n * n + skirt) * 3);
  const cell = proj.C / s / 256; // metres per source pixel
  const X0 = (x / s - proj.mx0) * proj.C, Z0 = (y / s - proj.my0) * proj.C;
  const H = (i, j) => g[Math.min(256, Math.max(0, j)) * 257 + Math.min(256, Math.max(0, i))];
  let o = 0;
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const si = i * step, sj = j * step;
    pos[o] = X0 + si * cell; pos[o + 1] = H(si, sj); pos[o + 2] = Z0 + sj * cell;
    const dx = (H(si + step, sj) - H(si - step, sj)) / (2 * step * cell), dz = (H(si, sj + step) - H(si, sj - step)) / (2 * step * cell);
    const l = Math.hypot(dx, 1, dz);
    nor[o] = -dx / l; nor[o + 1] = 1 / l; nor[o + 2] = -dz / l;
    o += 3;
  }
  // skirts hide cracks between tiles
  const edge = (i, j) => { const q = (j * n + i) * 3; pos[o] = pos[q]; pos[o + 1] = pos[q + 1] - 120; pos[o + 2] = pos[q + 2]; nor[o] = nor[q]; nor[o + 1] = nor[q + 1]; nor[o + 2] = nor[q + 2]; o += 3; };
  for (let i = 0; i < n; i++) edge(i, 0);
  for (let i = 0; i < n; i++) edge(i, n - 1);
  for (let j = 0; j < n; j++) edge(0, j);
  for (let j = 0; j < n; j++) edge(n - 1, j);
  const heights = g;
  return [{ pos, nor, heights, n }, [pos.buffer, nor.buffer, heights.buffer]];
}

// ---------- vector tiles ----------
class Pbf {
  constructor(b, p = 0, e = b.length) { this.b = b; this.p = p; this.e = e; }
  varint() { const b = this.b; let r = 0, s = 1, x; do { x = b[this.p++]; r += (x & 0x7f) * s; s *= 128; } while (x >= 0x80); return r; }
  skip(wt) { if (wt === 0) this.varint(); else if (wt === 1) this.p += 8; else if (wt === 2) this.p += this.varint(); else if (wt === 5) this.p += 4; }
  sub() { const l = this.varint(); const s = new Pbf(this.b, this.p, this.p + l); this.p += l; return s; }
}
const td = new TextDecoder();
function parseTile(buf) {
  const layers = {};
  const t = new Pbf(new Uint8Array(buf));
  while (t.p < t.e) {
    const tag = t.varint();
    if (tag >> 3 !== 3) { t.skip(tag & 7); continue; }
    const L = t.sub();
    const layer = { name: '', extent: 4096, keys: [], values: [], features: [] };
    while (L.p < L.e) {
      const g = L.varint(), f = g >> 3, wt = g & 7;
      if (f === 1) { const s = L.sub(); layer.name = td.decode(s.b.subarray(s.p, s.e)); }
      else if (f === 2) layer.features.push(L.sub());
      else if (f === 3) { const s = L.sub(); layer.keys.push(td.decode(s.b.subarray(s.p, s.e))); }
      else if (f === 4) {
        const s = L.sub(); let v = null;
        const dv = new DataView(s.b.buffer, s.b.byteOffset);
        while (s.p < s.e) {
          const g2 = s.varint(), f2 = g2 >> 3;
          if (f2 === 1) { const q = s.sub(); v = td.decode(q.b.subarray(q.p, q.e)); }
          else if (f2 === 2) { v = dv.getFloat32(s.p, true); s.p += 4; }
          else if (f2 === 3) { v = dv.getFloat64(s.p, true); s.p += 8; }
          else if (f2 === 4 || f2 === 5) v = s.varint();
          else if (f2 === 6) { const n = s.varint(); v = (n % 2) ? -(n + 1) / 2 : n / 2; }
          else if (f2 === 7) v = !!s.varint();
          else s.skip(g2 & 7);
        }
        layer.values.push(v);
      } else if (f === 5) layer.extent = L.varint();
      else L.skip(wt);
    }
    layers[layer.name] = layer;
  }
  return layers;
}
function readFeature(layer, F) {
  const f = new Pbf(F.b, F.p, F.e);
  const out = { type: 0, props: {}, rings: [] };
  let geom = null;
  while (f.p < f.e) {
    const g = f.varint(), n = g >> 3;
    if (n === 2) { const s = f.sub(); while (s.p < s.e) { const k = layer.keys[s.varint()]; out.props[k] = layer.values[s.varint()]; } }
    else if (n === 3) out.type = f.varint();
    else if (n === 4) geom = f.sub();
    else f.skip(g & 7);
  }
  if (geom) {
    let x = 0, y = 0, ring = null;
    while (geom.p < geom.e) {
      const c = geom.varint(), cmd = c & 7, cnt = c >> 3;
      if (cmd === 1 || cmd === 2) {
        for (let i = 0; i < cnt; i++) {
          const a = geom.varint(), b = geom.varint();
          x += (a % 2) ? -(a + 1) / 2 : a / 2; y += (b % 2) ? -(b + 1) / 2 : b / 2;
          if (cmd === 1) { ring = []; out.rings.push(ring); }
          ring.push(x, y);
        }
      }
    }
  }
  return out;
}
const area = (r) => { let a = 0; for (let i = 0, n = r.length; i < n; i += 2) { const j = (i + 2) % n; a += r[i] * r[j + 1] - r[j] * r[i + 1]; } return a / 2; };
// Group rings into polygons: in tile space (y down) exteriors have positive area.
function polygons(rings) {
  const out = []; let cur = null;
  for (const r of rings) {
    if (r.length < 6) continue;
    const a = area(r);
    if (a > 0 || !cur) { cur = [r]; out.push(cur); } else cur.push(r);
  }
  return out;
}
class Buf {
  constructor(stride) { this.s = stride; this.a = new Float32Array(stride * 4096); this.n = 0; this.idx = new Uint32Array(8192); this.m = 0; }
  v(...vals) { if ((this.n + 1) * this.s > this.a.length) { const b = new Float32Array(this.a.length * 2); b.set(this.a); this.a = b; } this.a.set(vals, this.n * this.s); return this.n++; }
  tri(a, b, c) { if (this.m + 3 > this.idx.length) { const b2 = new Uint32Array(this.idx.length * 2); b2.set(this.idx); this.idx = b2; } this.idx[this.m++] = a; this.idx[this.m++] = b; this.idx[this.m++] = c; }
  done() { return { data: this.a.slice(0, this.n * this.s), index: this.idx.slice(0, this.m), stride: this.s }; }
}
const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const ROAD = { motorway: [15, 1.0], trunk: [13, 0.95], primary: [11, 0.9], secondary: [9, 0.8], tertiary: [8, 0.7], minor: [6, 0.55], service: [3.5, 0.3], busway: [6, 0.5] };

async function vectorJob(m) {
  const { z, x, y, proj, want } = m;
  const s = 1 << z;
  const url = await vectorUrl(z, x, y);
  const pad = 0.02 / s;
  const [res, h] = await Promise.all([fetch(url), sampler(x / s - pad, y / s - pad, (x + 1) / s + pad, (y + 1) / s + pad)]);
  if (!res.ok) return [{ empty: true }, []];
  const layers = parseTile(await res.arrayBuffer());
  const out = {}; const transfer = [];
  const toM = (layer) => { const e = layer.extent; return (px, py) => [x / s + px / e / s, y / s + py / e / s]; };
  const X = (mx) => (mx - proj.mx0) * proj.C, Z = (my) => (my - proj.my0) * proj.C;

  if (want.buildings && layers.building) {
    const L = layers.building, M = toM(L), B = new Buf(10); // x y z | nx nz | u v seed H kind
    let count = 0;
    for (const F of L.features) {
      const f = readFeature(L, F);
      if (f.type !== 3 || f.props.hide_3d) continue;
      let H = +f.props.render_height || 0; const minH = +f.props.render_min_height || 0;
      for (const poly of polygons(f.rings)) {
        const ext = poly[0];
        // skip pieces whose centre lies in the tile buffer: the neighbour tile draws them
        let cx = 0, cy = 0; for (let i = 0; i < ext.length; i += 2) { cx += ext[i]; cy += ext[i + 1]; }
        cx /= ext.length / 2; cy /= ext.length / 2;
        if (cx < 0 || cy < 0 || cx >= L.extent || cy >= L.extent) continue;
        const seed = hash(cx * 0.731 + cy * 1.37 + x * 3.1 + y * 7.7);
        let hh = H; if (!hh || hh < 2.5) hh = 3 + seed * 6;
        const flat = []; const holes = []; let lo = 1e9, hi = -1e9;
        const pts = [];
        for (let r = 0; r < poly.length; r++) {
          const ring = poly[r]; let n = ring.length;
          if (ring[0] === ring[n - 2] && ring[1] === ring[n - 1]) n -= 2;
          if (r > 0) holes.push(flat.length / 2);
          const ringPts = [];
          for (let i = 0; i < n; i += 2) {
            const [mx, my] = M(ring[i], ring[i + 1]); const wx = X(mx), wz = Z(my); const gh = h(mx, my);
            if (r === 0) { lo = Math.min(lo, gh); hi = Math.max(hi, gh); }
            flat.push(wx, wz); ringPts.push(wx, wz);
          }
          pts.push(ringPts);
        }
        if (flat.length < 6) continue;
        const base = lo - 6, top = hi + hh, bot = minH > 0 ? lo + minH : base;
        const height = top - bot;
        // walls
        for (const rp of pts) {
          let u = seed * 40; const n = rp.length / 2;
          for (let i = 0; i < n; i++) {
            const j = (i + 1) % n; const ax = rp[i * 2], az = rp[i * 2 + 1], bx = rp[j * 2], bz = rp[j * 2 + 1];
            const dx = bx - ax, dz = bz - az, len = Math.hypot(dx, dz); if (len < 0.05) continue;
            const nx = -dz / len, nz = dx / len; // tile rings are clockwise on screen, so this points outward
            const a = B.v(ax, bot, az, nx, nz, u, 0, seed, height, 0), b = B.v(bx, bot, bz, nx, nz, u + len, 0, seed, height, 0);
            const c = B.v(bx, top, bz, nx, nz, u + len, height, seed, height, 0), d = B.v(ax, top, az, nx, nz, u, height, seed, height, 0);
            B.tri(a, c, b); B.tri(a, d, c); u += len;
          }
        }
        // roof
        const tris = earcut(flat, holes.length ? holes : null, 2);
        const o = B.n;
        for (let i = 0; i < flat.length; i += 2) B.v(flat[i], top, flat[i + 1], 0, 0, flat[i], flat[i + 1], seed, height, 1);
        for (let i = 0; i < tris.length; i += 3) B.tri(o + tris[i], o + tris[i + 2], o + tris[i + 1]);
        count++;
      }
    }
    out.buildings = B.done(); out.buildingCount = count; transfer.push(out.buildings.data.buffer, out.buildings.index.buffer);
  }

  if (want.roads && layers.transportation) {
    const L = layers.transportation, M = toM(L), B = new Buf(7); // x y z | u v bright seed
    for (const F of L.features) {
      const f = readFeature(L, F);
      if (f.type !== 2) continue;
      const cls = ROAD[f.props.class]; if (!cls) continue;
      if (f.props.brunnel === 'tunnel') continue;
      if (want.majorOnly && cls[0] < 8) continue;
      const bridge = f.props.brunnel === 'bridge';
      const w = cls[0] * (want.majorOnly ? 1.6 : 1) / 2;
      for (const ring of f.rings) {
        const n = ring.length / 2; if (n < 2) continue;
        const P = [];
        for (let i = 0; i < n; i++) { const [mx, my] = M(ring[i * 2], ring[i * 2 + 1]); P.push(X(mx), Math.max(0.4, h(mx, my)), Z(my)); }
        if (bridge) { const y0 = P[1], y1 = P[(n - 1) * 3 + 1]; let tot = 0; const acc = [0]; for (let i = 1; i < n; i++) { tot += Math.hypot(P[i * 3] - P[i * 3 - 3], P[i * 3 + 2] - P[i * 3 - 1]); acc.push(tot); } for (let i = 0; i < n; i++) P[i * 3 + 1] = Math.max(P[i * 3 + 1], y0 + (y1 - y0) * (tot ? acc[i] / tot : 0) + 4); }
        const seed = hash(ring[0] * 1.3 + ring[1] * 2.1 + x + y * 5.3);
        let u = 0, prev = -1;
        for (let i = 0; i < n; i++) {
          const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1);
          let dx = P[b * 3] - P[a * 3], dz = P[b * 3 + 2] - P[a * 3 + 2]; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l;
          if (i > 0) u += Math.hypot(P[i * 3] - P[i * 3 - 3], P[i * 3 + 2] - P[i * 3 - 1]);
          const px = P[i * 3], py = P[i * 3 + 1] + 0.35, pz = P[i * 3 + 2];
          const q = B.v(px - dz * w, py, pz + dx * w, u, -1, cls[1], seed); B.v(px + dz * w, py, pz - dx * w, u, 1, cls[1], seed);
          if (prev >= 0) { B.tri(prev, q, prev + 1); B.tri(prev + 1, q, q + 1); }
          prev = q;
        }
      }
    }
    out.roads = B.done(); transfer.push(out.roads.data.buffer, out.roads.index.buffer);
  }

  if (want.water && layers.water) {
    const L = layers.water, M = toM(L), B = new Buf(3);
    for (const F of L.features) {
      const f = readFeature(L, F);
      if (f.type !== 3 || f.props.brunnel === 'tunnel') continue;
      const ocean = f.props.class === 'ocean';
      for (const poly of polygons(f.rings)) {
        const flat = []; const holes = []; const o = B.n;
        for (let r = 0; r < poly.length; r++) {
          const ring = poly[r]; if (r > 0) holes.push(flat.length / 2);
          for (let i = 0; i < ring.length; i += 2) {
            // clamp to the tile so neighbours do not overlap
            const px = Math.min(L.extent, Math.max(0, ring[i])), py = Math.min(L.extent, Math.max(0, ring[i + 1]));
            const [mx, my] = M(px, py); flat.push(px, py);
            B.v(X(mx), ocean ? 0 : Math.max(0, h(mx, my)) + 0.25, Z(my));
          }
        }
        const tris = earcut(flat, holes.length ? holes : null, 2);
        for (let i = 0; i < tris.length; i += 3) B.tri(o + tris[i], o + tris[i + 2], o + tris[i + 1]);
      }
    }
    out.water = B.done(); transfer.push(out.water.data.buffer, out.water.index.buffer);
  }

  if (want.labels && layers.place) {
    const L = layers.place, M = toM(L); out.labels = [];
    for (const F of L.features) {
      const f = readFeature(L, F); if (f.type !== 1 || !f.rings[0]) continue;
      const px = f.rings[0][0], py = f.rings[0][1]; if (px < 0 || py < 0 || px >= L.extent || py >= L.extent) continue;
      const [mx, my] = M(px, py);
      out.labels.push({ name: f.props['name:latin'] || f.props.name || '', cls: f.props.class, rank: f.props.rank || 9, x: X(mx), y: h(mx, my), z: Z(my) });
    }
  }
  return [out, transfer];
}

self.onmessage = async (e) => {
  const m = e.data;
  try {
    const [data, transfer] = m.kind === 'terrain' ? await terrainJob(m) : await vectorJob(m);
    self.postMessage({ id: m.id, ok: true, data }, transfer);
  } catch (err) {
    self.postMessage({ id: m.id, ok: false, error: String(err) });
  }
};
