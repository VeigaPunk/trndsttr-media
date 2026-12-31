// The covers of the film: both apps on phones, over their own colours.   NODE_PATH=$(npm root -g) node cover.js FORNO_SHOT NACAR_SHOT OUT_DIR LANG...
// LANG is pt or en, or pt-polish and en-polish for the second film.
// The shots are phone screens (9:19.5), at least 780 px wide, in the language of the cover.
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const [a, b, out, ...langs] = process.argv.slice(2), pic = p => "data:image/" + (p.endsWith("png") ? "png" : "jpeg") + ";base64," + fs.readFileSync(p).toString("base64");
const says = { pt: ["2 apps", "2 sites", "feitos no celular"], en: ["2 apps", "2 websites", "made on a phone"],
  "pt-polish": ["3 IAs", "2 apps", "DeepSeek, Kimi, Fable"], "en-polish": ["3 AIs", "2 apps", "DeepSeek, Kimi, Fable"] };
(async () => {
  const browser = await chromium.launch();
  for (const lang of langs) for (const wide of [true, false]) {
    const [w, h] = wide ? [1280, 720] : [1080, 1920], [one, two, how] = says[lang], short = two.length < 8;
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const phone = (src, css) => `<div class=ph style="${css}"><img src="${pic(src)}"></div>`;
    await page.setContent(`<style>*{margin:0;box-sizing:border-box}body{width:${w}px;height:${h}px;overflow:hidden;position:relative;font-family:"Inter Display",Inter,sans-serif;color:#fff;background:#12307f}
      .n{position:absolute;inset:0;background:#0f2622;clip-path:${wide ? "polygon(74% 0,100% 0,100% 100%,66% 100%)" : "polygon(0 0,100% 0,100% 100%,0 100%)"}}
      .f{position:absolute;inset:0;background:#1a3f9c}
      .ph{position:absolute;border-radius:${wide ? 46 : 64}px;padding:${wide ? 9 : 12}px;background:#0b0e11;box-shadow:0 0 0 2px #ffffff30,0 30px 60px #0009}
      .ph img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 0;border-radius:${wide ? 38 : 53}px}
      .t{position:absolute;font-weight:900;letter-spacing:-.05em;line-height:.86;white-space:nowrap}
      .h{position:absolute;font-weight:800;letter-spacing:-.025em;background:#86dfc9;color:#0b0e11;padding:.2em .5em .26em;border-radius:.3em;white-space:nowrap}</style>
      <div class=f></div><div class=n${wide ? "" : ' style="clip-path:polygon(0 60%,100% 50%,100% 100%,0 100%)"'}></div>
      ${wide ? phone(a, "width:322px;height:690px;left:600px;top:92px;transform:rotate(-5deg)") + phone(b, "width:322px;height:690px;left:918px;top:44px;transform:rotate(4deg)")
             : phone(a, "width:520px;height:1118px;left:26px;top:790px;transform:rotate(-5deg)") + phone(b, "width:520px;height:1118px;left:536px;top:850px;transform:rotate(4deg)")}
      <div class=t style="${wide ? "left:46px;top:108px;font-size:172px" : "left:58px;top:96px;font-size:262px"}">${one}</div>
      <div class=t style="${wide ? `left:46px;top:300px;font-size:${short ? 172 : 108}px` : `left:58px;top:${short ? 366 : 380}px;font-size:${short ? 236 : 186}px`};color:#ffb35c">${two}</div>
      <div class=h style="${wide ? `left:46px;top:${short ? 500 : 452}px;font-size:${how.length > 18 ? 45 : 56}px` : `left:58px;top:${short ? 616 : 590}px;font-size:80px`}">${how}</div>`);
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, `cover-${lang}-${wide ? "wide" : "tall"}.jpg`), type: "jpeg", quality: 92 });
    await page.close();
  }
  await browser.close();
})();
