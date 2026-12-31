// Drives the Poeira 82 of the max effort run with two thumbs, for ../opdcode/play.js. The first run's game has bot-poeira.js.
// GAME_LANG (pt or en), TITLE (seconds on the opening first), STAGE (1-9 skips ahead), PROG (how far into it, 0 to 1).
const middle = (page, id) => page.evaluate(id => { const r = document.getElementById(id).getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, r: r.width / 2 }; }, id);
module.exports = async g => {
  const s = g.state, send = (type, touchPoints) => g.cdp.send("Input.dispatchTouchEvent", { type, touchPoints });
  if (g.frame === 0) {
    s.stick = await middle(g.page, "stick"); s.go = await middle(g.page, "btn-go"); s.x = 0;
    if (process.env.GAME_LANG) await g.page.evaluate(want => { if (!document.documentElement.lang.startsWith(want)) document.getElementById("btn-lang").click(); }, process.env.GAME_LANG);
  }
  const wait = Math.ceil(+(process.env.TITLE || 0) * g.fps);
  if (g.frame < wait + 2) return;
  if (g.frame === wait + 2) return g.tap(s.go.x, s.go.y);
  if (g.frame < wait + 6) return;
  const look = await g.page.evaluate(([n, prog]) => {
    const { game } = window.__poeira;
    if (n && !window.__sent) { window.__sent = true; game.startStage(n - 1); game.pz = game.track.length * prog; }
    const ahead = game.vehicles.filter(v => !v.done).map(v => ({ dz: v.z - game.pz, x: v.x, closing: game.speed - v.speed })).filter(v => v.dz > 0 && v.dz < 130).sort((a, b) => a.dz - b.dz).slice(0, 4);
    return { state: game.state, x: game.px, drift: game.track.curveAt(game.pz + 6) * game.speed * 1.55, turn: 2.5 * game.speed / 110, ahead, speed: game.speed, fuel: game.fuel, storm: game.storm, progress: game.progress, score: game.score };
  }, [+(process.env.STAGE || 0), +(process.env.PROG || 0)]);
  if (g.frame % (g.fps * +(process.env.TELL || 5)) === 0) console.log(JSON.stringify({ ...look, ahead: look.ahead.length }));
  if (look.state !== "playing") {
    if (s.down) { await send("touchEnd", []); s.down = false; }
    if (g.frame % 60 === 0) await g.tap(s.go.x, s.go.y);
    return;
  }
  // The free lane closest to the car, past everything near.
  let best = 0, cost = 1e9;
  for (let lane = -0.9; lane <= 0.91; lane += 0.1) {
    let c = Math.abs(lane - look.x) * 0.5 + Math.abs(lane) * 0.15;
    for (const v of look.ahead) { const gap = Math.abs(lane - v.x); if (gap < 0.68) c += (0.68 - gap) * 30 * (1 - v.dz / 160); }
    if (c < cost) { cost = c; best = lane; }
  }
  const want = Math.max(-1, Math.min(1, (best - look.x) * 4 + look.drift / Math.max(0.3, look.turn)));
  s.x += (want - s.x) * 0.5;
  const reach = s.x === 0 ? 0 : Math.sign(s.x) * (0.24 + 0.76 * Math.abs(s.x)); // past the dead zone in the middle of the stick
  const thumbs = [{ x: s.stick.x + reach * s.stick.r, y: s.stick.y, id: 1 }, { x: s.go.x, y: s.go.y, id: 2 }];
  if (!s.down) { await send("touchStart", [{ ...thumbs[0], x: s.stick.x }]); await send("touchStart", [{ ...thumbs[0], x: s.stick.x }, thumbs[1]]); s.down = true; }
  else await send("touchMove", thumbs);
};
