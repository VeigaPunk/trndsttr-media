// node snap.js DIR OUT_PREFIX  — phone screenshots of the three screens, plus console errors
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
let [dir, out] = process.argv.slice(2); dir = path.resolve(dir);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webmanifest': 'application/manifest+json' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(dir, u);
  if (!f.startsWith(path.resolve(dir))) { r.writeHead(403); return r.end() }
  fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d) }) }).listen(0);
(async () => {
  const b = await chromium.launch(), base = `http://127.0.0.1:${srv.address().port}`;
  const ctx = await b.newContext({ viewport: { width: 412, height: 892 }, deviceScaleFactor: 1, locale: 'pt-BR', hasTouch: true, isMobile: true });
  for (const [name, url] of [['site', '/index.html'], ['cardapio', '/cardapio.html'], ['app', '/app/index.html?mesa=7']]) {
    const p = await ctx.newPage(); const errs = [];
    p.on('console', m => m.type() === 'error' && errs.push(m.text())); p.on('pageerror', e => errs.push(String(e)));
    await p.goto(base + url, { waitUntil: 'networkidle' }).catch(e => errs.push(String(e)));
    await p.waitForTimeout(800);
    await p.screenshot({ path: `${out}-${name}-top.png` });
    await p.screenshot({ path: `${out}-${name}-full.png`, fullPage: true });
    console.log(name, 'height', await p.evaluate(() => document.documentElement.scrollHeight), 'errors', errs.slice(0, 5));
    await p.close();
  }
  await b.close(); srv.close();
})();
