// The covers of the two films.   NODE_PATH=$(npm root -g) node cover.js MEDIA OUT_DIR   (MEDIA/LANG-tall/still.jpg and MEDIA/LANG-wide/still.jpg)
const { chromium } = require("playwright"), fs = require("fs");
const [media, out] = process.argv.slice(2), pic = (p) => "data:image/jpeg;base64," + fs.readFileSync(p).toString("base64");
const says = { en: ["3 INCHES", "TOO LONG", "This website caught it"], pt: ["PODE ISSO", "NO SÁBADO?", "O site respondeu tudo"] };
(async () => {
  const browser = await chromium.launch();
  for (const lang of ["en", "pt"]) for (const wide of [true, false]) {
    const [w, h] = wide ? [1280, 720] : [1080, 1920], [one, two, how] = says[lang], big = wide ? 124 : lang === "pt" ? 156 : 168;
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    await page.setContent(`<style>*{margin:0;box-sizing:border-box}body{width:${w}px;height:${h}px;overflow:hidden;background:#0c0f12;font-family:"Inter Display",Inter,sans-serif;color:#fff}
      img{position:absolute;${wide ? "inset:0;width:100%;height:100%;object-fit:cover" : "left:30px;top:660px;width:1020px;border-radius:44px"}}
      .s{position:absolute;inset:0;background:${wide ? "linear-gradient(90deg,#0c0f12f2 0,#0c0f12e0 48%,#0c0f1200 72%)" : "none"}}
      .t{position:absolute;left:${wide ? 48 : 60}px;font-weight:900;letter-spacing:-.04em;line-height:.92;font-size:${big}px;white-space:nowrap}
      .h{position:absolute;left:${wide ? 48 : 60}px;font-weight:800;font-size:${wide ? 46 : 62}px;letter-spacing:-.02em;background:#ffd84d;color:#17150a;padding:.2em .5em .26em;border-radius:.3em;white-space:nowrap}</style>
      <img src="${pic(`${media}/${lang}-${wide ? "wide" : "tall"}/still.jpg`)}"><div class=s></div>
      <div class=t style="top:${wide ? 190 : 200}px">${one}<br><span style="color:#ffd84d">${two}</span></div><div class=h style="top:${wide ? 470 : 540}px">${how}</div>`);
    await page.waitForTimeout(150);
    await page.screenshot({ path: `${out}/cover-${lang}-${wide ? "wide" : "tall"}.jpg`, type: "jpeg", quality: 90 });
  }
  await browser.close();
})();
