// Draws the film frame by frame:   NODE_PATH=$(npm root -g) node render.js FILM.json OUT.mp4 [FROM TO] [--still T OUT.jpg]
const { chromium } = require('playwright'), { spawn } = require('child_process'), fs = require('fs'), path = require('path'), http = require('http');
(async () => {
  const [file, out, a, b, c] = process.argv.slice(2), film = JSON.parse(fs.readFileSync(file)), here = __dirname;
  const serve = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); const f = u.startsWith('/film/') ? path.join(here, u.slice(6)) : u;
    fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': f.endsWith('.html') ? 'text/html' : f.endsWith('.svg') ? 'image/svg+xml' : 'application/octet-stream' }); r.end(d) }) }).listen(0);
  const browser = await chromium.launch({ args: ['--disable-gpu-vsync', '--force-color-profile=srgb', '--disable-lcd-text'] });
  const page = await browser.newPage({ viewport: { width: film.width, height: film.height } });
  page.on('console', m => m.type() === 'error' && console.error(m.text())); page.on('pageerror', e => console.error(String(e)));
  await page.goto(`http://127.0.0.1:${serve.address().port}/film/stage.html`);
  await page.evaluate(f => ready(f), film);
  if (out === '--still') { for (const t of a.split(',')) { await page.evaluate(x => draw(x), Math.max(0, +t - .1)); await page.evaluate(x => draw(x), +t); await page.screenshot({ path: `${b}-${t}.jpg`, type: 'jpeg', quality: 88 }) } await browser.close(); process.exit(0) }
  const cdp = await page.context().newCDPSession(page), from = Math.round((+a || 0) * film.fps), to = Math.round((+b || film.end) * film.fps);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(film.fps), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-threads', '2', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const began = Date.now();
  for (let n = from; n < to; n++) {
    await page.evaluate(t => draw(t), n / film.fps);
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true });
    if (!ff.stdin.write(Buffer.from(data, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if ((n - from) % 150 === 149) console.log(`${n - from + 1}/${to - from}  ${((n - from + 1) / (Date.now() - began) * 1000).toFixed(1)} fps`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await browser.close(); process.exit(0);
})().catch(e => { console.error(e); process.exit(1) });
