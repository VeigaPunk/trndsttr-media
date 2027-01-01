// Firework sounds, synthesised from noise and a falling sine. The same function feeds WebAudio on
// the site and the offline mix of the films, so nothing here is a recording.
import { T } from './fireworks.js';

export function renderBoom(rate, { size = 1, crackle = 0, far = 0, seed = 1 }) {
  const len = Math.floor(rate * (1.6 + crackle * 1.6)); const out = new Float32Array(len);
  let s = (seed * 2654435761) >>> 0 || 1; const rnd = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 2147483648 - 1; };
  let lp = 0, lp2 = 0; const cut = (0.16 - 0.11 * far) * (1.1 - 0.25 * size); let ph = 0;
  for (let i = 0; i < len; i++) {
    const t = i / rate;
    const env = Math.exp(-t * (5.5 - 2.5 * size)) * Math.min(1, t * 400);
    lp += (rnd() - lp) * cut; lp2 += (lp - lp2) * cut * 1.6;
    const f = 38 + 70 * Math.exp(-t * 16); ph += 2 * Math.PI * f / rate;
    let v = lp2 * 3.2 * env + Math.sin(ph) * Math.exp(-t * 6.5) * 0.9 * (0.6 + 0.4 * size);
    v += rnd() * Math.exp(-t * 60) * 0.35 * (1 - far); // the crack
    if (crackle > 0 && t > 0.35) { const ce = Math.exp(-(t - 0.35) * 1.6) * crackle; if (Math.abs(rnd()) > 0.992 - 0.004 * crackle) v += rnd() * ce * 0.9; }
    out[i] = v;
  }
  return out;
}

export function shellSound(sh, dist) {
  const size = Math.min(1, Math.max(0, ((sh.speed || 100) - 90) / 90));
  const gain = 0.9 / (1 + dist / 380) * (0.55 + 0.45 * size);
  const crackle = sh.type === T.STROBE ? 1 : sh.type === T.WILLOW ? 0.6 : sh.type === T.PALM ? 0.3 : 0;
  return { delay: Math.min(3.5, dist / 343), gain, size, crackle, far: Math.min(1, dist / 4000) };
}

export class Sound {
  constructor() { this.ctx = null; this.on = false; this.cache = new Map(); this.played = new WeakSet(); }
  enable() {
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
      this.ctx = new AC(); this.out = this.ctx.createDynamicsCompressor(); this.master = this.ctx.createGain(); this.master.gain.value = 0.8;
      this.out.connect(this.master); this.master.connect(this.ctx.destination);
    }
    this.ctx.resume(); this.on = true;
  }
  disable() { this.on = false; if (this.ctx) this.ctx.suspend(); }
  buffer(p) {
    const key = [Math.round(p.size * 3), Math.round(p.crackle * 2), Math.round(p.far * 3), p.variant].join('/');
    let b = this.cache.get(key);
    if (!b) { const d = renderBoom(this.ctx.sampleRate, { size: Math.round(p.size * 3) / 3, crackle: Math.round(p.crackle * 2) / 2, far: Math.round(p.far * 3) / 3, seed: 7 + p.variant * 13 }); b = this.ctx.createBuffer(1, d.length, this.ctx.sampleRate); b.copyToChannel(d, 0); this.cache.set(key, b); }
    return b;
  }
  // Called every frame with the live shells: plays each one once, late by the speed of sound.
  tick(shells, t, cam, quiet = 1) {
    if (!this.on || !this.ctx) return;
    for (const sh of shells) {
      if (!sh || this.played.has(sh)) continue; const a = t - sh.t0; if (a < 0) continue; if (a > 1) { this.played.add(sh); continue; }
      const dx = sh.pos[0] - cam.x, dy = sh.pos[1] - cam.y, dz = sh.pos[2] - cam.z; const dist = Math.hypot(dx, dy, dz);
      const p = shellSound(sh, dist); p.variant = Math.floor((sh.seed || 0) * 3);
      const src = this.ctx.createBufferSource(); src.buffer = this.buffer(p); src.playbackRate.value = 0.85 + (sh.seed || 0.5) * 0.3;
      const g = this.ctx.createGain(); g.gain.value = p.gain * quiet; src.connect(g); g.connect(this.out);
      src.start(this.ctx.currentTime + Math.max(0, p.delay - a)); this.played.add(sh);
    }
  }
}
