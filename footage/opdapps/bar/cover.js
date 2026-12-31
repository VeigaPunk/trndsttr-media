// The covers of the bar film: the tab on a phone, over the bar's own colours.   NODE_PATH=$(npm root -g) node cover.js SHOT_PT SHOT_EN OUT_DIR
// The shots are phone screens (9:19.5), at least 780 px wide. Gives OUT_DIR/cover-{pt,en}-{wide,tall}.png.
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const [pt, en, out] = process.argv.slice(2), pic = p => "data:image/png;base64," + fs.readFileSync(p).toString("base64");
const says = { pt: ["App do bar", "feito no celular", "com Open Design Go", pt], en: ["Bar tab app", "made on a phone", "with Open Design Go", en] };
(async () => {
  const browser = await chromium.launch();
  for (const lang of ["pt", "en"]) for (const wide of [true, false]) {
    const [w, h] = wide ? [1280, 720] : [1080, 1920], [one, two, how, shot] = says[lang];
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    await page.setContent(`<style>*{margin:0;box-sizing:border-box}body{width:${w}px;height:${h}px;overflow:hidden;position:relative;font-family:"Inter Display",Inter,sans-serif;color:#efe9db;background:#14241c}
      .g{position:absolute;inset:0;background:radial-gradient(circle at ${wide ? "78% 50%" : "50% 72%"},#2c4a39 0,#14241c 62%)}
      .ph{position:absolute;border-radius:${wide ? 46 : 64}px;padding:${wide ? 9 : 12}px;background:#0b0e11;box-shadow:0 0 0 2px #ffffff30,0 30px 60px #0009}
      .ph img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 0;border-radius:${wide ? 38 : 53}px}
      .t{position:absolute;font-weight:900;letter-spacing:-.05em;line-height:.9;white-space:nowrap}
      .h{position:absolute;font-weight:800;letter-spacing:-.025em;background:#edb62c;color:#14241c;padding:.2em .5em .26em;border-radius:.3em;white-space:nowrap}</style>
      <div class=g></div>
      <div class=ph style="${wide ? "width:322px;height:690px;left:860px;top:60px;transform:rotate(4deg)" : "width:600px;height:1290px;left:240px;top:760px;transform:rotate(3deg)"}"><img src="${pic(shot)}"></div>
      <div class=t style="${wide ? "left:56px;top:150px;font-size:132px" : "left:58px;top:130px;font-size:178px"}">${one}</div>
      <div class=t style="${wide ? "left:56px;top:290px;font-size:92px" : "left:58px;top:316px;font-size:122px"};color:#edb62c">${two}</div>
      <div class=h style="${wide ? "left:56px;top:432px;font-size:50px" : "left:58px;top:494px;font-size:70px"}">${how}</div>`);
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, `cover-${lang}-${wide ? "wide" : "tall"}.png`) });
    await page.close();
  }
  await browser.close();
})();
