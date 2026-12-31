// Films a website frame by frame on a clock of its own, so that it is smooth however long a frame takes to draw.
//
//   NODE_PATH=$(npm root -g) node web.js URL|DIR OUT.mp4 STEPS.json [--width 1400] [--height 788] [--lang pt-BR] [--phone yes] [--shots DIR] [--keep KEY=VALUE]
//
// STEPS.json is a list: ["wait", S], ["scroll", PIXELS, S], ["to", SELECTOR, S] (scrolls it into the middle), ["top", S],
// ["move", SELECTOR, S], ["click", SELECTOR], ["type", TEXT], ["go", PATH], ["fast", S, TIMES] (S seconds of film show TIMES as many),
// ["shot", NAME], ["mark", NAME]. A selector is one of
// Playwright's, such as text=Reservar. A pointer is drawn on the page, or a finger with --phone. --keep puts one value in localStorage first. Marks and errors are printed.
const { chromium } = require("playwright"), { spawn } = require("child_process"), { once } = require("events");
const http = require("http"), fs = require("fs"), path = require("path");
const [from, out, plan, ...rest] = process.argv.slice(2);
const opt = { width: 1400, height: 788, lang: "pt-BR", phone: "", shots: "", scale: "", keep: "", at: "2026-12-30T19:06:00" };
for (let i = 0; i < rest.length; i += 2) opt[rest[i].slice(2)] = rest[i + 1];
const fps = 30, ms = 1000 / fps, scale = +opt.scale || (opt.phone ? 1080 / opt.width : 1920 / opt.width);

const clock = ([start, phone]) => {
  const raf = window.requestAnimationFrame.bind(window), RealDate = Date, frames = new Map(), timers = new Map(), held = new WeakSet();
  let now = 0, id = 1;
  performance.now = () => now;
  window.Date = class extends RealDate { constructor(...a) { a.length ? super(...a) : super(start + now) } static now() { return start + now } };
  window.requestAnimationFrame = f => (frames.set(++id, f), id); window.cancelAnimationFrame = i => frames.delete(i);
  const later = every => (f, wait = 0, ...a) => { timers.set(++id, { at: now + Math.max(+wait || 0, 1), f, a, every: every ? Math.max(+wait || 0, 4) : 0 }); return id };
  window.setTimeout = later(false); window.setInterval = later(true); window.clearTimeout = window.clearInterval = i => timers.delete(i);
  window.__step = ms => {
    const goal = now + ms;
    for (;;) {
      let next = null;
      for (const [i, t] of timers) if (t.at <= goal && (!next || t.at < next[1].at)) next = [i, t];
      if (!next) break;
      const [i, t] = next; now = Math.max(now, t.at); if (t.every) t.at += t.every; else timers.delete(i);
      try { typeof t.f === "function" && t.f(...t.a) } catch (e) { console.error("timer: " + e) }
    }
    now = goal; const due = [...frames.values()]; frames.clear();
    for (const f of due) try { f(now) } catch (e) { console.error("frame: " + e) }
    for (const a of document.getAnimations()) {
      if (typeof ScrollTimeline !== "undefined" && a.timeline instanceof ScrollTimeline) continue;
      if (!held.has(a)) { held.add(a); a.pause() }
      if (a.playState !== "paused") continue;
      const end = a.effect ? a.effect.getComputedTiming().endTime : 0, at = (+a.currentTime || 0) + ms * (a.playbackRate || 1);
      if (Number.isFinite(end) && at >= end) a.finish(); else a.currentTime = at;
    }
    return new Promise(ok => raf(() => ok(now)));
  };
  window.__hand = (x, y, down) => {
    let e = document.getElementById("__hand");
    if (!e) {
      e = document.createElement("div"); e.id = "__hand"; e.setAttribute("aria-hidden", "true"); e.popover = "manual";
      e.style.cssText = "all:initial;position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;overflow:visible;background:none;border:0;margin:0;padding:0";
      e.innerHTML = phone ? '<div style="width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(20,26,34,.26);border:2px solid rgba(255,255,255,.75);box-sizing:border-box"></div>'
        : '<svg width="30" height="38" viewBox="0 0 30 38" style="display:block"><path d="M3 2v27l7-6 5 12 5-2-5-12h10z" fill="#14181d" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>';
      document.documentElement.append(e);
    }
    if (document.querySelector("dialog[open],[popover]:popover-open:not(#__hand)")) { if (e.matches(":popover-open")) e.hidePopover(); e.showPopover() }
    e.style.transform = `translate(${x}px,${y}px) scale(${down ? .82 : 1})`; e.style.opacity = phone && !down ? 0 : 1;
  };
};
const smooth = x => x * x * (3 - 2 * x);

(async () => {
  let base = from, server;
  if (!/^https?:/.test(from)) {
    const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json", ".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".woff2": "font/woff2", ".webmanifest": "application/manifest+json" }, root = path.resolve(from);
    server = http.createServer((q, r) => {
      const file = path.join(root, path.normalize(decodeURIComponent(q.url.split("?")[0])).replace(/\/$/, "/index.html"));
      if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) return r.writeHead(404).end();
      r.writeHead(200, { "content-type": types[path.extname(file)] || "application/octet-stream" }).end(fs.readFileSync(file));
    }).listen(0, "127.0.0.1");
    await once(server, "listening"); base = `http://127.0.0.1:${server.address().port}/`;
  }
  const browser = await chromium.launch({ args: ["--force-color-profile=srgb", "--disable-lcd-text", "--hide-scrollbars"] });
  const context = await browser.newContext({ viewport: { width: +opt.width, height: +opt.height }, deviceScaleFactor: scale, isMobile: !!opt.phone, hasTouch: !!opt.phone, locale: opt.lang, timezoneId: "America/Sao_Paulo", serviceWorkers: "block" });
  await context.addInitScript(clock, [new Date(opt.at + "-03:00").getTime(), !!opt.phone]);
  if (opt.keep) await context.addInitScript(([k, v]) => { try { localStorage.setItem(k, v) } catch {} }, [opt.keep.split("=")[0], opt.keep.slice(opt.keep.indexOf("=") + 1)]);  // a choice the visitor made before, such as the language
  const page = await context.newPage(), cdp = await context.newCDPSession(page), told = new Set();
  const tell = m => { if (!told.has(m)) { told.add(m); console.log(m.slice(0, 260)) } };
  page.on("console", m => m.type() === "error" && tell("console: " + m.text())); page.on("pageerror", e => tell("error: " + e));
  page.on("dialog", d => { tell("dialog: " + d.message()); d.accept() });
  page.setDefaultTimeout(8000);
  const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", "30", "-i", "-", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-preset", "fast", "-crf", "13", "-pix_fmt", "yuv420p", out], { stdio: ["pipe", "inherit", "inherit"] });
  let n = 0, speed = 1, hand = opt.phone ? [opt.width / 2, opt.height * .7] : [opt.width * .62, opt.height * .56], down = false;
  const frame = async () => {
    const [x, y] = await page.evaluate(async ([ms, x, y, down]) => { __hand(x, y, down); await __step(ms); return [scrollX, scrollY] }, [ms * speed, ...hand, down]);  // the cut is counted from the top of the page
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 95, clip: { x, y, width: +opt.width, height: +opt.height, scale } }); n++;
    if (!ff.stdin.write(Buffer.from(data, "base64"))) await once(ff.stdin, "drain");
  };
  const run = async s => { for (let i = 0; i < Math.round(s * fps); i++) await frame() };
  const over = async (s, f) => { const all = Math.max(1, Math.round(s * fps)); for (let i = 1; i <= all; i++) { await f(smooth(i / all)); await frame() } };
  const find = async sel => { const all = page.locator(sel), many = await all.count(); for (let i = 0; i < many; i++) if (await all.nth(i).isVisible()) return all.nth(i); throw new Error("not on the page: " + sel) };
  const middle = async sel => { const b = await (await find(sel)).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2] };
  const scroll = async (dy, s, sel) => {
    const was = await page.evaluate(() => { document.documentElement.style.scrollBehavior = "auto"; return scrollY });
    await over(s, x => page.evaluate(y => window.scrollTo({ top: y, behavior: "instant" }), was + dy * x));
  };
  const steps = {
    wait: run, scroll, fast: async (s, times) => { speed = times; await run(s); speed = 1 }, top: async (s = .8) => scroll(-await page.evaluate(() => scrollY), s),
    to: async (sel, s = 1) => { const [, y] = await middle(sel); await scroll(y - opt.height * .5, s) },
    move: async (sel, s = .7) => { const [x, y] = await middle(sel), [a, b] = hand; await over(s, p => { hand = [a + (x - a) * p, b + (y - b) * p] }); if (!opt.phone) await page.mouse.move(...hand) },
    click: async sel => {
      let [x, y] = await middle(sel);
      if (y < 60 || y > opt.height - 60) { await steps.to(sel, .8); [x, y] = await middle(sel) }
      if (opt.phone) hand = [x, y]; else await steps.move(sel, .6);
      down = true; await run(.14); if (opt.phone) await page.touchscreen.tap(...hand); else await page.mouse.click(...hand);
      await run(.1); down = false; await run(.35);
    },
    drag: async (sel, dx, dy, s = 1) => { const [x, y] = await middle(sel); hand = [x, y]; down = true; const t = (type, x, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y }] });
      await t("touchStart", x, y); await over(s, async p => { hand = [x + dx * p, y + dy * p]; await t("touchMove", ...hand) }); await t("touchEnd"); down = false; await run(.3) },
    type: async text => { for (const c of text) { await page.keyboard.type(c); await run(.075) } },
    go: async where => { await page.goto(new URL(where, base).href, { waitUntil: "load" }); await page.evaluate(() => document.fonts.ready); await page.waitForLoadState("networkidle").catch(() => {}); },
    shot: async name => { fs.mkdirSync(opt.shots || ".", { recursive: true }); await page.screenshot({ path: path.join(opt.shots || ".", name + ".jpg"), type: "jpeg", quality: 90 }) },
    mark: async name => console.log(`mark ${(n / fps).toFixed(2)} ${name}`),
  };
  await steps.go("");
  for (const [what, ...more] of JSON.parse(fs.readFileSync(plan))) {
    try { await steps[what](...more) } catch (e) { console.log(`!! ${(n / fps).toFixed(1)} ${what} ${more.join(" ")}: ${String(e).split("\n")[0].slice(0, 160)}`) }
  }
  ff.stdin.end(); await once(ff, "close"); await browser.close(); server?.close(); console.log(`${out}: ${(n / fps).toFixed(1)} s`);
})().catch(e => { console.error(e); process.exit(1) });
