// Draws a film frame by frame: node capture.mjs W H outDir startFrame endFrame [fps] [cut] [base]
import { chromium } from 'playwright';
import fs from 'node:fs';
const [W, H, out, a, b, fpsArg, cutArg, baseArg] = process.argv.slice(2);
const fps = +(fpsArg || 30), cut = cutArg || 'film', base = baseArg || 'http://localhost:8787/index.html';
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: +W, height: +H }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 600)));
await page.goto(`${base}?capture=1&cut=${cut}`);
await page.waitForFunction(() => window.__virada && window.__virada.captureReady, null, { timeout: 180000 });
const starts = await page.evaluate((c) => window.__virada.CUTS[c].segs.map((s) => Math.round(s[0] * 1000) / 1000), cut);
const t00 = Date.now(); let first = true;
for (let f = +a; f < +b; f++) {
  const file = `${out}/f${String(f).padStart(5, '0')}.jpg`;
  if (fs.existsSync(file)) continue;
  const t = f / fps;
  const fresh = first || starts.some((s) => t >= s && t - 1 / fps < s);
  if (fresh) await page.evaluate(([c, tt]) => window.__virada.captureFrame(c, tt), [cut, t]);
  await page.evaluate(([c, tt]) => window.__virada.captureFrame(c, tt), [cut, t]);
  await page.screenshot({ path: file + '.tmp', type: 'jpeg', quality: 96 });
  fs.renameSync(file + '.tmp', file);
  first = false;
  if (f % 25 === 0) console.log(f, ((Date.now() - t00) / 1000).toFixed(0) + 's');
}
await browser.close(); console.log('done', a, b);
