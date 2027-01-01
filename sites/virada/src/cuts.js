// Camera scripts for the films. Each cut maps a time in seconds to one shot, so any frame can be
// drawn on its own. Positions are metres from the place's centre: x east, y above ground, z south.
const lerp = (a, b, u) => a + (b - a) * u;
const v3 = (a, b, u) => [lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u)];
const ss = (u) => { u = Math.min(1, Math.max(0, u)); return u * u * (3 - 2 * u); };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const orbit = (deg, r, h) => [Math.sin(deg * Math.PI / 180) * r, h, Math.cos(deg * Math.PI / 180) * r];
const START = Date.UTC(2026, 11, 31, 10, 0, 0), END = Date.UTC(2027, 0, 1, 12, 0, 0);
const fade = (u, len, a = 0.35, b = 0.35) => Math.min(a ? ss(u * len / a) : 1, b ? ss((1 - u) * len / b) : 1);

// [start, length, fn(u, t, env)] in order
function film(lang) {
  const segs = [];
  const add = (len, fn) => { const start = segs.length ? segs[segs.length - 1][0] + segs[segs.length - 1][1] : 0; segs.push([start, len, fn]); };
  const RIO_SHOW = { seed: 2027, rate: 1.15, to: 90, alt: [170, 340] };
  // 1. Copacabana, already in full swing
  add(7.5, (u, t, env) => { const P = env.aspect < 1; return { mode: 'local', place: 'rio', show: RIO_SHOW, showT: 24 + t, exposure: fade(u, 7.5, 0, 0),
    cam: { pos: v3([1250, 55, 820], [1020, 120, 1080], ss(u)), look: v3([150, 215, -180], [60, 235, -120], u), fov: P ? 84 : 60 } }; });
  // 2. straight up
  add(3.6, (u, t, env) => { const P = env.aspect < 1; const k = u * u * u; return { mode: 'local', place: 'rio', show: RIO_SHOW, showT: 24 + 7.5 + t, exposure: fade(u, 3.6, 0, 0.5), hud: u < 0.45,
    cam: { pos: [1020 - 300 * k, 120 + 16000 * k, 1080 + 300 * k], look: [60 + 200 * k, 235 - 235 * ss(u * 1.6), -120 + 300 * k], fov: P ? 84 : 60 } }; });
  // 3. the planet, a few minutes after midnight in Rio
  add(5.4, (u, t, env) => { const P = env.aspect < 1; const k = 1 - Math.pow(1 - u, 2.6); return { mode: 'globe', utc: Date.UTC(2027, 0, 1, 3, 6, 0), showT: 6 + t, schedule: 'ambient', rate: 9, seed: 5, exposure: fade(u, 5.4, 0.5, 0),
    cam: { lat: lerp(-22.97, -6, k), lon: lerp(-43.18, -52, k), dist: lerp(1.035, P ? 5.7 : 3.2, k), fov: 36 } }; });
  // 4. the turn of the year, zone by zone
  const RL = 13;
  add(RL + 1.5, (u, t, env) => { const P = env.aspect < 1; const ru = clamp(t / RL, 0, 1); const utc = START + (END - START) * ru; const h = (utc / 3600000) % 24; const mid = -(h - 12) * 15 + 180;
    const lon0 = -52; const e = ss(t / 2.2); let target = mid - 16; let d = ((target - lon0 + 540) % 360) - 180; const lon = lon0 + d * e;
    return { mode: 'globe', utc, line: Math.min(1, t / 1.5) * Math.min(1, (RL + 1.2 - t) / 1.2), showT: t, schedule: 'replay', replayLen: RL, clock: { u: ru }, exposure: fade(u, RL + 1.5, 0, 0.4),
      cam: { lat: lerp(-6, 16, e), lon: t < 2.2 ? lon : target, dist: P ? 5.7 : 3.2, fov: 36 } }; });
  // 5. New York, from the Hudson
  add(8.2, (u, t, env) => { const P = env.aspect < 1; return { mode: 'local', place: 'nyc', show: { seed: 77, rate: 0.95, to: 80, alt: [190, 350], sites: [[-2700, -1150], [-2760, -620], [-2800, -80], [-2840, 460], [-2880, 1000]] }, showT: 22 + t, exposure: fade(u, 8.2),
    cam: { pos: v3([-3620, 45, 780], [-3520, 120, -520], ss(u)), look: v3([-1200, 250, 300], [-1200, 270, -300], u), fov: P ? 84 : 56 } }; });
  // 6. Hong Kong
  add(7.6, (u, t, env) => { const P = env.aspect < 1; return { mode: 'local', place: 'hongkong', show: { seed: 31, rate: 1.1, to: 80, alt: [190, 360] }, showT: 26 + t, exposure: fade(u, 7.6),
    cam: { pos: v3([-900, 70, -900], [700, 110, -760], ss(u)), look: v3([0, 230, 700], [100, 240, 800], u), fov: P ? 84 : 58 } }; });
  // 7. down Avenida Paulista in São Paulo, between the towers
  add(7.2, (u, t, env) => { const P = env.aspect < 1; const d = [0.738, 0, 0.675]; const s = lerp(-620, -330, u); return { mode: 'local', place: 'saopaulo', show: { seed: 9, rate: 1.1, to: 80, alt: [210, 340] }, showT: 30 + t, exposure: 0.55 * fade(u, 7.2),
    cam: { pos: [d[0] * s - 20, lerp(66, 50, u), d[2] * s + 22], ground: true, look: [d[0] * (s + 520) - 20, lerp(150, 215, ss(u)), d[2] * (s + 520) + 22], fov: P ? 92 : 70 } }; });
  // 8. 2027 over Copacabana
  add(9.5, (u, t, env) => { const P = env.aspect < 1; const r = [0.46, 0, -0.888];
    return { mode: 'local', place: 'rio', show: { seed: 404, rate: 1.0, to: 19.5, finale: 7, alt: [150, 300], digits: [{ t0: 10.2, center: [420, 340, 215], right: r, spacing: 250, speed: 190, riseH: 310 }, { t0: 14.6, center: [420, 340, 215], right: r, spacing: 250, speed: 190, riseH: 310, color: [1.0, 0.9, 0.55] }] }, showT: 7.5 + t, exposure: fade(u, 9.5, 0.35, 0.8),
      cam: { pos: v3([1290, 40, 660], [1350, 75, 700], ss(u)), look: v3([420, 260, 215], [420, 310, 215], ss(u * 2)), fov: P ? 88 : 58 } }; });
  const length = segs[segs.length - 1][0] + segs[segs.length - 1][1];
  return { length, segs, at(t, env) { let s = segs[segs.length - 1]; for (const q of segs) if (t < q[0] + q[1]) { s = q; break; } const lt = clamp(t - s[0], 0, s[1]); const shot = s[2](lt / s[1], lt, env); shot.lang = lang; return shot; } };
}

export const CUTS = {
  film: film('en'),
  test: { length: 10, at(t, env) {
    const q = new URLSearchParams(location.search); const place = q.get('place') || 'rio';
    if (q.get('globe')) return { mode: 'globe', cam: { lat: +(q.get('lat') || -10), lon: +(q.get('lon') || -45), dist: +(q.get('dist') || 3.2) }, utc: Date.UTC(2027, 0, 1, +(q.get('h') || 3), 0, 0), showT: 20 + t, schedule: 'ambient' };
    const deg = +(q.get('deg') || 300), r = +(q.get('r') || 1500), h = +(q.get('h') || 260);
    return { mode: 'local', place, showT: 30 + t, cam: { pos: orbit(deg + t * 2, r, h), look: [0, +(q.get('ly') || 150), 0], fov: +(q.get('fov') || 58) } };
  } },
};
