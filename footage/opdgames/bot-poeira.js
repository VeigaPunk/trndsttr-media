// Drives Poeira 82 with two thumbs: one drags the lever, the other holds the gas. Used by ../opdcode/play.js.
// GAME_LANG (pt or en), TITLE (seconds on the opening first), STAGE (1-9 skips ahead), PROG (how far into it, 0 to 1).
const at = (page, id) => page.evaluate(id => { const r = document.getElementById(id).getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, r: r.width / 2 }; }, id);
module.exports = async g => {
  const s = g.state, send = (type, touchPoints) => g.cdp.send("Input.dispatchTouchEvent", { type, touchPoints });
  if (g.frame === 0) {
    s.stick = await at(g.page, "base"); s.gas = await at(g.page, "gas"); s.x = 0;
    if (process.env.GAME_LANG) await g.page.evaluate(want => { if (!document.documentElement.lang.startsWith(want)) document.getElementById("btn-idioma").click(); }, process.env.GAME_LANG);
    if (process.env.STAGE) await g.page.evaluate(([n, prog]) => { window.__stage = +n; window.__prog = +prog; }, [process.env.STAGE, process.env.PROG || 0]);
  }
  const wait = +(process.env.TITLE || 0) * g.fps;
  if (g.frame < wait + 2) return;
  if (g.frame === Math.ceil(wait) + 2) { await g.tap(s.gas.x, s.gas.y); return; }
  if (g.frame < wait + 6) return;
  const look = await g.page.evaluate(async () => {
    const { G, startStage } = await import(new URL("js/game.js", location.href).href);
    if (window.__stage) { const n = window.__stage; window.__stage = 0; startStage(n); if (window.__prog) G.camZ = G.track.length * window.__prog; }
    const tr = G.track, seg = tr.segs[Math.min(tr.segs.length - 2, Math.floor(G.camZ / 200) + 2)];
    const ahead = tr.vehicles.map(v => ({ dz: v.z - G.camZ, off: v.off })).filter(v => v.dz > -300 && v.dz < 4200).sort((a, b) => a.dz - b.dz).slice(0, 3);
    return { mode: G.mode, x: G.playerX, curve: seg.curve, speed: G.speed, ahead, prog: G.camZ / tr.length };
  });
  g.last = look;
  if (look.mode !== "PLAY") { if (s.down) { await send("touchEnd", []); s.down = false; } if (look.mode !== "TITLE" && g.frame % 45 === 0) await g.tap(s.gas.x, s.gas.y); return; }
  // The free lane closest to the car, past everything near.
  let best = 0, cost = 1e9;
  for (let lane = -0.8; lane <= 0.8; lane += 0.1) {
    let c = Math.abs(lane - look.x) * 0.5 + Math.abs(lane) * 0.15;
    for (const v of look.ahead) { const gap = Math.abs(lane - v.off); if (gap < 0.46) c += (0.46 - gap) * 30 * (1 - v.dz / 5200); }
    if (c < cost) { cost = c; best = lane; }
  }
  const want = Math.max(-1, Math.min(1, (best - look.x) * 4 + look.curve * 0.05));
  s.x += (want - s.x) * 0.45;
  const points = [{ x: s.stick.x + s.x * s.stick.r * 0.68, y: s.stick.y, id: 1 }, { x: s.gas.x, y: s.gas.y, id: 2 }];
  if (!s.down) { await send("touchStart", [{ x: s.stick.x, y: s.stick.y, id: 1 }]); await send("touchStart", [{ x: s.stick.x, y: s.stick.y, id: 1 }, points[1]]); s.down = true; }
  else await send("touchMove", points);
};
