// Mixes the firework sound of a film offline, with the same synth the site plays live.
// node sound.mjs out.wav [cut] [base]
import { chromium } from 'playwright';
import fs from 'node:fs';
const [out, cutArg, baseArg] = process.argv.slice(2);
const cut = cutArg || 'film', base = baseArg || 'http://localhost:8787/index.html';
const browser = await chromium.launch({ args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 320, height: 180 }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 600)));
await page.goto(`${base}?capture=1&cut=${cut}`);
await page.waitForFunction(() => window.__virada && window.__virada.captureReady, null, { timeout: 180000 });
const info = await page.evaluate(async (cut) => {
  const ev = await window.__virada.soundEvents(cut, 30);
  const { renderBoom } = await import('./src/audio.js');
  const rate = 48000, len = Math.ceil((window.__virada.CUTS[cut].length + 4) * rate);
  const L = new Float32Array(len), R = new Float32Array(len); const cache = new Map();
  for (const e of ev) {
    const variant = e.seed % 3; const key = [Math.round(e.size * 3), Math.round(e.crackle * 2), Math.round(e.far * 3), variant].join('/');
    let b = cache.get(key); if (!b) { b = renderBoom(rate, { size: Math.round(e.size * 3) / 3, crackle: Math.round(e.crackle * 2) / 2, far: Math.round(e.far * 3) / 3, seed: 7 + variant * 13 }); cache.set(key, b); }
    const pr = 0.85 + (e.seed / 1000) * 0.3; const pan = ((e.seed * 37) % 100) / 100 * 1.2 - 0.6; const gl = e.gain * Math.min(1, 1 - pan), gr = e.gain * Math.min(1, 1 + pan);
    const start = Math.floor(e.t * rate); const n = Math.floor(b.length / pr);
    for (let i = 0; i < n && start + i < len; i++) { if (start + i < 0) continue; const x = i * pr, i0 = Math.floor(x), f = x - i0; const v = b[i0] * (1 - f) + (b[i0 + 1] || 0) * f; L[start + i] += v * gl; R[start + i] += v * gr; }
  }
  window.__mix = { L, R }; return { events: ev.length, len, rate, list: ev.map((e) => [e.t, e.gain]) };
}, cut);
const pcm = Buffer.alloc(info.len * 4);
const CH = 240000;
for (let o = 0; o < info.len; o += CH) {
  const b64 = await page.evaluate(([o, CH]) => { const { L, R } = window.__mix; const n = Math.min(CH, L.length - o); const a = new Int16Array(n * 2); for (let i = 0; i < n; i++) { a[2 * i] = Math.max(-1, Math.min(1, Math.tanh(L[o + i] * 0.55))) * 32767; a[2 * i + 1] = Math.max(-1, Math.min(1, Math.tanh(R[o + i] * 0.55))) * 32767; } let s = ''; const u = new Uint8Array(a.buffer); for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s); }, [o, CH]);
  Buffer.from(b64, 'base64').copy(pcm, o * 4);
}
const h = Buffer.alloc(44); h.write('RIFF', 0); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(info.rate, 24); h.writeUInt32LE(info.rate * 4, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(pcm.length, 40);
fs.writeFileSync(out, Buffer.concat([h, pcm])); fs.writeFileSync(out + '.json', JSON.stringify(info.list));
console.log('events', info.events, 'seconds', (info.len / info.rate).toFixed(1));
await browser.close();
