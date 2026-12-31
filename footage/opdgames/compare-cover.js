// The covers of the comparison: two games made twice, default effort on the left, max on the right.
//   NODE_PATH=$(npm root -g) node compare-cover.js DEFAULT_1 DEFAULT_2 MAX_1 MAX_2 OUT_DIR      four stills of the finished games
const { chromium } = require("playwright"), fs = require("fs");
const stills = process.argv.slice(2, 6).map(p => "data:image/jpeg;base64," + fs.readFileSync(p).toString("base64")), out = process.argv[6];
const says = { pt: ["PADRÃO", "MÁXIMO", "Esforço da IA: mesmos 2 jogos"], en: ["DEFAULT", "MAX", "AI effort: same 2 games"] };
(async () => {
  const browser = await chromium.launch();
  for (const lang of ["pt", "en"]) for (const wide of [true, false]) {
    const [w, h] = wide ? [1280, 720] : [1080, 1920], [one, two, what] = says[lang], big = wide ? 112 : 104, gap = 6;
    const order = wide ? [0, 1, 2, 3] : [0, 2, 1, 3], cols = wide ? 4 : 2;
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    await page.setContent(`<style>*{margin:0;box-sizing:border-box}body{width:${w}px;height:${h}px;overflow:hidden;background:#0c0f12;font-family:"Inter Display",Inter,sans-serif;color:#fff}
      .g{position:absolute;inset:0;display:grid;grid-template-columns:repeat(${cols},1fr);gap:${gap}px}.g img{width:100%;height:100%;object-fit:cover;min-height:0}
      .mid{position:absolute;left:50%;top:0;bottom:0;width:14px;margin-left:-7px;background:#0c0f12}
      .t{position:absolute;width:50%;text-align:center;font-weight:900;font-size:${big}px;letter-spacing:-.045em;line-height:1}
      .t span{display:inline-block;padding:.08em .22em .14em;border-radius:.16em;color:#fff}
      .h{position:absolute;left:0;right:0;text-align:center}.h span{display:inline-block;background:#0c0f12;font-weight:800;font-size:${wide ? 50 : 62}px;letter-spacing:-.02em;padding:.3em .6em .36em;border-radius:.3em}</style>
      <div class=g>${order.map(n => `<img src="${stills[n]}" style="object-position:50% ${n % 2 ? 45 : 30}%">`).join("")}</div><div class=mid></div>
      <div class=t style="left:0;${wide ? "bottom:40px" : "top:690px"}"><span style="background:#b3650f">${one}</span></div>
      <div class=t style="left:50%;${wide ? "bottom:40px" : "top:690px"}"><span style="background:#0f7d64">${two}</span></div>
      <div class=h style="${wide ? "top:34px" : "top:852px"}"><span>${what}</span></div>`);
    await page.waitForTimeout(200);
    await page.screenshot({ path: `${out}/compare-${lang}-${wide ? "wide" : "tall"}.jpg`, type: "jpeg", quality: 92 });
    await page.close();
  }
  await browser.close();
})();
