// Play a web game frame by frame on a clock of its own, and save every frame.
//
//   NODE_PATH=$(npm root -g) node play.js GAME_DIR OUT.mp4 --bot BOT.js [--seconds 20] [--fps 30] [--skip 0] [--lang pt-BR] [--seed 7]
//
// The phones the takes are filmed on have no graphics card, so a 3D game stutters there. Here the same files run in a
// browser whose clock only moves when a frame has been saved: the game is as smooth as on a real phone, however long
// each frame takes to draw. BOT.js plays: it exports `async (game) => {}`, called before each frame with
// { t, frame, page, swipe(dx, dy), tap(x, y), done() }. `--skip` runs that many seconds without saving them. The same
// `--seed` gives the same run again, and `--every 30` saves one frame in 30, for a quick look at a long run.
//
// With `--sound yes`, OUT is the sound of that run (a .wav) instead: the same steps, at the pace of a real clock, with
// next to no picture. The game plays the same way, so the sound fits the video frame for frame.
// `--stem` sets window.__stem, for a copy of a game that can leave its music or its effects out.
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const { once } = require("events");
const http = require("http"), fs = require("fs"), path = require("path");

const [dir, out, ...rest] = process.argv.slice(2);
const opt = { seconds: 20, fps: 30, skip: 0, every: 1, lang: "pt-BR", width: 412, height: 892, bot: null, seed: 7, sound: "", stem: "" };
for (let i = 0; i < rest.length; i += 2) opt[rest[i].slice(2)] = rest[i + 1];
const fps = Number(opt.fps), step = 1000 / fps, scale = +opt.scale || (opt.sound ? 0.15 : 1080 / opt.width);

const clock = seed => {
  let s = seed >>> 0;
  window.__chance = Math.random; // for the sound code, which runs on the real clock and would change the run (see watch.py)
  Math.random = () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const real = { raf: window.requestAnimationFrame.bind(window) };
  let now = 0, id = 1;
  const start = 1767225600000, frames = new Map(), timers = new Map(), RealDate = Date;
  performance.now = () => now;
  window.Date = class extends RealDate { constructor(...a) { a.length ? super(...a) : super(start + now); } static now() { return start + now; } };
  window.requestAnimationFrame = f => (frames.set(++id, f), id);
  window.cancelAnimationFrame = i => frames.delete(i);
  const later = every => (f, wait = 0, ...a) => {
    timers.set(++id, { at: now + Math.max(+wait || 0, 1), f, a, every: every ? Math.max(+wait || 0, 4) : 0 });
    return id;
  };
  window.setTimeout = later(false); window.setInterval = later(true);
  window.clearTimeout = window.clearInterval = i => timers.delete(i);
  const connect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (to, ...a) {
    if (to instanceof AudioDestinationNode && window.__sound) {
      if (!window.__tap || window.__tap.context !== this.context) {
        window.__tap = this.context.createMediaStreamDestination();
        const recorder = window.__recorder = new MediaRecorder(window.__tap.stream, { audioBitsPerSecond: 256000 }), parts = [];
        recorder.ondataavailable = e => parts.push(e.data);
        window.__heard = () => new Promise(ok => { recorder.onstop = async () => { const b = new Uint8Array(await new Blob(parts).arrayBuffer()); let t = ""; for (let i = 0; i < b.length; i += 32768) t += String.fromCharCode(...b.subarray(i, i + 32768)); ok(btoa(t)); }; recorder.stop(); });
        window.__began = now;
        recorder.start();
      }
      connect.call(this, window.__tap);
    }
    return connect.call(this, to, ...a);
  };
  const held = new WeakSet();
  window.__step = (ms, quick) => {
    const goal = now + ms;
    for (;;) {
      let next = null;
      for (const [i, t] of timers) if (t.at <= goal && (!next || t.at < next[1].at)) next = [i, t];
      if (!next) break;
      const [i, t] = next;
      now = Math.max(now, t.at);
      if (t.every) t.at += t.every; else timers.delete(i);
      try { typeof t.f === "function" ? t.f(...t.a) : 0; } catch (e) { console.error("timer: " + e); }
    }
    now = goal;
    const due = [...frames.values()]; frames.clear();
    for (const f of due) try { f(now); } catch (e) { console.error("frame: " + e + " " + (e.stack || "").split("\n")[1]); }
    for (const a of document.getAnimations()) {
      if (!held.has(a)) { held.add(a); a.pause(); }
      if (a.playState !== "paused") continue;
      const end = a.effect ? a.effect.getComputedTiming().endTime : 0, at = (+a.currentTime || 0) + ms * (a.playbackRate || 1);
      if (Number.isFinite(end) && at >= end) a.finish(); else a.currentTime = at;
    }
    return quick ? now : new Promise(ok => real.raf(() => ok(now)));
  };
};

(async () => {
  const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json", ".png": "image/png", ".webp": "image/webp", ".glb": "model/gltf-binary" };
  const root = path.resolve(dir);
  const server = http.createServer((q, r) => {
    const file = path.join(root, path.normalize(decodeURIComponent(q.url.split("?")[0])).replace(/\/$/, "/index.html"));
    if (!file.startsWith(root) || !fs.existsSync(file)) return r.writeHead(404).end();
    r.writeHead(200, { "content-type": types[path.extname(file)] || "application/octet-stream" }).end(fs.readFileSync(file));
  }).listen(0, "127.0.0.1");
  await once(server, "listening");
  const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--mute-audio", "--autoplay-policy=no-user-gesture-required"] });
  const context = await browser.newContext({ viewport: { width: +opt.width, height: +opt.height }, deviceScaleFactor: scale, isMobile: true, hasTouch: true, locale: opt.lang, ignoreHTTPSErrors: false });
  await context.addInitScript(clock, +opt.seed);
  if (opt.sound) await context.addInitScript(stem => { window.__sound = true; window.__stem = stem; }, opt.stem);
  const page = await context.newPage(), cdp = await context.newCDPSession(page);
  const seen = new Set();
  page.on("console", m => { if (["error", "warning"].includes(m.type()) && !seen.has(m.text())) { seen.add(m.text()); console.log("page:", m.text().slice(0, 300)); } });
  page.on("pageerror", e => console.log("page error:", String(e).slice(0, 300)));
  await page.goto(`http://127.0.0.1:${server.address().port}/index.html`, { waitUntil: "networkidle" }).catch(e => console.log(String(e).slice(0, 200)));
  const touch = (type, x, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y }] });
  let over = false, frame = 0;
  const game = {
    page, cdp, fps, state: {},
    get t() { return frame / fps; },
    get frame() { return frame; },
    done() { over = true; },
    async tap(x, y) { await touch("touchStart", x, y); await touch("touchEnd"); },
    async swipe(dx, dy, x = opt.width / 2, y = opt.height * 0.6) {
      await touch("touchStart", x, y);
      for (const part of [0.35, 0.7, 1]) await touch("touchMove", x + dx * part, y + dy * part);
      await touch("touchEnd");
    },
    async shot(file) { await page.screenshot({ path: file }); },
  };
  const bot = opt.bot ? require(path.resolve(opt.bot)) : async () => {};
  const total = Math.round((+opt.skip + +opt.seconds) * fps);
  if (opt.sound) {
    let began = Date.now(), late = 0;
    for (; frame < total && !over; frame++) {
      await bot(game);
      await page.evaluate(ms => window.__step(ms, true), step);
      const wait = began + (frame + 1) * step - Date.now();
      if (wait > 1) await new Promise(ok => setTimeout(ok, wait)); else if (frame >= opt.skip * fps) late = Math.max(late, -wait);
    }
    const heard = await page.evaluate(async () => ({ from: window.__began, data: await window.__heard() }));
    fs.writeFileSync(out + ".webm", Buffer.from(heard.data, "base64"));
    const from = +opt.skip * 1000 - heard.from; // the recording starts when the game first makes a sound
    const af = from >= 0 ? `atrim=start=${from / 1000},asetpts=PTS-STARTPTS` : `adelay=${Math.round(-from)}:all=1`;
    const cut = spawn("ffmpeg", ["-v", "error", "-y", "-i", out + ".webm", "-af", `aresample=48000:async=1000,${af},apad`, "-t", String((frame - opt.skip * fps) / fps), "-ac", "2", out], { stdio: "inherit" });
    await once(cut, "close"); fs.unlinkSync(out + ".webm");
    await browser.close(); server.close();
    console.log(`${out}: ${(frame / fps).toFixed(1)} s, at most ${late.toFixed(0)} ms late`);
    return;
  }
  const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(fps), "-i", "-", "-vf", `scale=${Math.round(opt.width * scale / 2) * 2}:-2:flags=lanczos,setsar=1`, "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-pix_fmt", "yuv420p", out], { stdio: ["pipe", "inherit", "inherit"] });
  const began = Date.now();
  for (; frame < total && !over; frame++) {
    await bot(game);
    const saved = frame / fps >= +opt.skip && frame % +opt.every === 0;
    await page.evaluate(([ms, quick]) => window.__step(ms, quick), [step, !saved]);
    if (!saved) continue;
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 96, optimizeForSpeed: true });
    if (!ff.stdin.write(Buffer.from(data, "base64"))) await once(ff.stdin, "drain");
    if (frame % (fps * 5) === 0) console.log(`${(frame / fps).toFixed(0)} s, ${((Date.now() - began) / (frame + 1)).toFixed(0)} ms a frame`);
  }
  ff.stdin.end(); await once(ff, "close");
  await browser.close(); server.close();
  console.log(`${out}: ${frame} frames in ${((Date.now() - began) / 1000).toFixed(0)} s`);
})().catch(e => { console.error(e); process.exit(1); });
