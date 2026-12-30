// The covers of the film: both key arts and what was made.   NODE_PATH=$(npm root -g) node cover.js POEIRA_ART FEIRA_ART OUT_DIR
const { chromium } = require("playwright"), fs = require("fs");
const [a, b, out] = process.argv.slice(2), pic = p => "data:image/jpeg;base64," + fs.readFileSync(p).toString("base64");
const says = { pt: ["2 JOGOS", "2 COMERCIAIS", "feitos no celular"], en: ["2 GAMES", "2 ADS", "made on a phone"] };
(async () => {
  const browser = await chromium.launch();
  for (const lang of ["pt", "en"]) for (const wide of [true, false]) {
    const [w, h] = wide ? [1280, 720] : [1080, 1920], [one, two, how] = says[lang], big = wide ? (lang === "pt" ? 118 : 150) : (lang === "pt" ? 138 : 190);
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const half = wide ? ["polygon(0 0,54% 0,46% 100%,0 100%)", "polygon(54% 0,100% 0,100% 100%,46% 100%)"] : ["polygon(0 0,100% 0,100% 47%,0 53%)", "polygon(0 53%,100% 47%,100% 100%,0 100%)"];
    const place = wide ? ["left:0;top:0;width:54%;height:100%;object-position:50% 62%", "right:0;top:0;width:54%;height:100%;object-position:50% 52%"] : ["left:0;top:0;width:100%;height:54%;object-position:50% 68%", "left:0;bottom:0;width:100%;height:54%;object-position:50% 60%"];
    await page.setContent(`<style>*{margin:0;box-sizing:border-box}body{width:${w}px;height:${h}px;overflow:hidden;background:#0b0e11;font-family:"Inter Display",Inter,sans-serif;color:#fff}
      .p{position:absolute;inset:0}.p img{position:absolute;object-fit:cover}
      .t{position:absolute;font-weight:900;letter-spacing:-.04em;line-height:.9;font-size:${big}px;-webkit-text-stroke:${big * .16}px #0b0e11;paint-order:stroke fill;white-space:nowrap}
      .h{position:absolute;font-weight:800;font-size:${wide ? 54 : 76}px;letter-spacing:-.02em;background:#86dfc9;color:#0b0e11;padding:.18em .5em .24em;border-radius:.3em;white-space:nowrap}</style>
      <div class=p style="clip-path:${half[0]}"><img style="${place[0]}" src="${pic(a)}"></div><div class=p style="clip-path:${half[1]}"><img style="${place[1]}" src="${pic(b)}"></div>
      <div class=t style="${wide ? "left:44px;bottom:172px" : "left:60px;top:780px"};color:#ffc14d">${one}</div>
      <div class=t style="${wide ? "left:44px;bottom:44px" : "left:60px;top:" + (800 + big * .95) + "px"};color:#ff8f5a">${two}</div>
      <div class=h style="${wide ? "right:36px;top:34px" : "left:60px;top:" + (850 + big * 1.95) + "px"}">${how}</div>`);
    await page.waitForTimeout(200);
    await page.screenshot({ path: `${out}/cover-${lang}-${wide ? "wide" : "tall"}.jpg`, type: "jpeg", quality: 92 });
    await page.close();
  }
  await browser.close();
})();
