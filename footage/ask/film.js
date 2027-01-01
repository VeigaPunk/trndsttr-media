// Films the two Ask sites, one take per shot.   node film.js SITE_URL LANG phone|wide OUT_DIR [SHOT ...]
// ASK_CODE unlocks DeepSeek and Kimi for the "models" shot. Frames come from the browser itself, at full pixel size.
const { chromium } = require("playwright"), fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const [, , URL_, LANG, FRAME, OUT, ...ONLY] = process.argv;
const T = JSON.parse(fs.readFileSync(path.join(__dirname, "questions.json")))[LANG];
const phone = FRAME === "phone";
const size = phone ? { viewport: { width: 460, height: 634 }, deviceScaleFactor: 1020 / 460 } : { viewport: { width: 1200, height: 675 }, deviceScaleFactor: 1.6 };
const rest = (ms) => new Promise((r) => setTimeout(r, ms));

async function take(browser, name, start, act) {
  const context = await browser.newContext({ ...size, locale: LANG === "pt" ? "pt-BR" : "en-US" });
  const page = await context.newPage();
  await start(page);
  const dir = fs.mkdtempSync(path.join(OUT, `.${name}-`)), cdp = await context.newCDPSession(page), frames = [], marks = {};
  cdp.on("Page.screencastFrame", async (f) => {
    frames.push(f.metadata.timestamp); fs.writeFileSync(path.join(dir, `${frames.length}.jpg`), Buffer.from(f.data, "base64"));
    await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, everyNthFrame: 2 });
  await rest(300);
  const zero = Date.now() / 1000;
  await act(page, (mark) => { marks[mark] = +(Date.now() / 1000 - (frames[0] ?? zero)).toFixed(2); });
  await rest(500);
  await cdp.send("Page.stopScreencast"); await rest(100);
  const end = Date.now() / 1000;
  fs.writeFileSync(path.join(dir, "list"), frames.map((t, i) => `file '${i + 1}.jpg'\nduration ${Math.max(0.001, (frames[i + 1] ?? end) - t).toFixed(4)}`).join("\n") + `\nfile '${frames.length}.jpg'\n`);
  const out = path.join(OUT, `${name}.mp4`);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", path.join(dir, "list"), "-vf", "fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", out]);
  fs.rmSync(dir, { recursive: true });
  fs.writeFileSync(path.join(OUT, `${name}.json`), JSON.stringify({ frames: frames.length, seconds: +(end - frames[0]).toFixed(1), marks }, null, 1));
  console.log(name, frames.length, "frames", (end - frames[0]).toFixed(1), "s", JSON.stringify(marks));
  await context.close();
}
const open = async (page) => { await page.locator("site-ask .open").click(); await rest(350); };
const type = async (page, text, pace = 28) => { await page.locator("site-ask textarea").pressSequentially(text, { delay: pace }); await rest(300); };
const send = async (page, mark, tag) => {
  const before = await page.locator("site-ask .cost").count();
  await page.keyboard.press("Enter"); mark(`${tag}sent`);
  await page.locator("site-ask .answer").last().locator("li, p").first().waitFor({ timeout: 120000 }); mark(`${tag}first`);
  await page.waitForFunction((n) => document.querySelector("site-ask").shadowRoot.querySelectorAll(".cost").length > n, before, { timeout: 150000 }); mark(`${tag}done`);
};
const glide = (page, to, ms) => page.evaluate(([to, ms]) => new Promise((ok) => { const log = document.querySelector("site-ask").shadowRoot.querySelector(".log"), from = log.scrollTop, end = Math.min(to, log.scrollHeight - log.clientHeight), t0 = performance.now(); const step = (t) => { const k = Math.min(1, (t - t0) / ms); log.scrollTop = from + (end - from) * (k < .5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2); k < 1 ? requestAnimationFrame(step) : ok(); }; requestAnimationFrame(step); }), [to, ms]);
const go = (where) => async (page) => { await page.goto(URL_ + where); await page.waitForFunction(() => document.querySelector("site-ask")?.shadowRoot, null, { timeout: 15000 }); await page.evaluate(() => document.fonts.ready); await rest(900); };

const shots = {
  ask: [go("/"), async (page, mark) => {
    await rest(500); mark("open"); await open(page); await type(page, T.question); await send(page, mark, ""); await rest(1200);
    mark("read"); await glide(page, 1e6, 5000); await rest(1500); mark("end");
    for (const [i, id] of T.rules.entries()) {
      if (i) await open(page);
      await glide(page, 0, 300);
      const cite = page.locator(`site-ask a.cite[href="#${id}"]`).first();
      if (!(await cite.count())) { mark(`missing-${id}`); continue; }
      await cite.scrollIntoViewIfNeeded(); await rest(700); mark(`tap${i}`); await cite.click(); if (!phone) { await rest(500); await page.locator("site-ask .close").click(); } await rest(phone ? 2600 : 2100); mark(`shown${i}`);
    }
  }],
  old: [go("/compare"), async (page, mark) => {
    const box = page.locator("#old-form input");
    await rest(1000); mark("start"); await box.pressSequentially(T.question, { delay: 16 }); await rest(250); await page.keyboard.press("Enter"); mark("sent"); await rest(2200); mark("refused");
    await box.pressSequentially("5", { delay: 60 }); await rest(250); await page.keyboard.press("Enter"); mark("agent"); await rest(2600); mark("queue");
    if (!phone) { await page.locator("site-ask textarea").click(); await type(page, T.question, 10); await send(page, mark, "ask-"); await rest(2500); }
    mark("end");
  }],
  models: [async (page) => { await go(`/#ask=${process.env.ASK_CODE}`)(page); }, async (page, mark) => {
    await open(page);
    for (const [i, model] of ["deepseek-v4.1-flash-1214", "kimi-k3.2-flash"].entries()) {
      await page.locator("site-ask select").selectOption(model); await rest(900); mark(`pick${i}`);
      await type(page, T.short, 14); await send(page, mark, `${i}-`); await rest(500); await glide(page, 1e6, 1200); await rest(1200); mark(`cost${i}`);
    }
  }],
  guide: [go("/"), async (page, mark) => {
    const ids = await page.evaluate(async () => (await (await fetch("/guide.json")).json()).pages.flatMap((p) => p.sections.slice(0, 1).map((s) => s.id)));
    mark("start");
    for (const id of ids) { await page.evaluate((id) => { location.hash = id; }, id); await rest(480); }
    mark("end");
  }],
  polish: [async (page) => { await page.route("**/wipe", (r) => r.fulfill({ path: path.join(__dirname, "wipe.html"), contentType: "text/html" })); await page.goto(`${URL_}/wipe`); await rest(2500); }, async (page, mark) => {
    mark("start"); await rest(400); await page.evaluate(() => window.show(3200)); mark("wiped"); await rest(700); await page.evaluate(() => window.roll(3800)); mark("end");
  }],
};
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  for (const name of ONLY.length ? ONLY : Object.keys(shots)) await take(browser, name, ...shots[name]);
  await browser.close();
})().catch((error) => { console.error(error); process.exit(1); });
