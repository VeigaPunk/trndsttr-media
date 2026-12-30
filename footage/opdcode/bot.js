// Plays a three-lane runner through real swipes. Reads the game's own state through window.__read, which the copy of
// the game made for the capture exposes; the game itself is not changed.
const think = () => {
  const k = window.__read(); if (!k || k.state !== "run") return k || { state: "none" };
  const { x, y, lane, sp } = k, X = k.lanes;
  const info = l => {
    let hard = 1e9, soft = null, coins = 0, ramp = 0, side = false;
    for (const o of k.obs) {
      if (o.x !== null && Math.abs(o.x - X[l]) > 0.6) continue;
      if (o.back < -0.8) continue;
      const under = y >= o.top - 0.35;
      if (o.kind === "ramp") { if (o.front > -1 && o.front < 45) ramp = 1; if (o.front < 0.5 && l !== lane && y < 1.2 && o.back > 0) side = true; continue; }
      if (o.kind === "beam" || o.kind === "barrier") { if (o.front > -1.2 && !under && (!soft || o.front < soft.front)) soft = { kind: o.kind, front: o.front }; if (o.x !== null && o.front < 1.2 && o.back > -0.6) side = side || !under; continue; }
      if (under) continue;
      const viaRamp = o.kind === "train" && k.obs.some(r => r.kind === "ramp" && r.x === o.x && Math.abs(r.back - o.front) < (k.rampGap || 0.6) && r.front > -1);
      if (viaRamp && o.front > 3) continue;
      if (o.front < 2.0) side = true;
      hard = Math.min(hard, Math.max(o.front, 0));
    }
    for (const c of k.coins) if (Math.abs(c.x - X[l]) < 0.6 && c.a > 2 && c.a < 38) coins += 1 / (1 + c.a / 25);
    for (const c of k.powers) if (Math.abs(c.x - X[l]) < 0.6 && c.a > 2 && c.a < 45) coins += 12;
    return { hard, soft, coins, ramp, side };
  };
  return { state: "run", lane, L: [0, 1, 2].map(info), settled: Math.abs(x - X[lane]) < 0.35, sp, y, grounded: k.grounded, jet: k.jet, dist: k.dist, score: k.score, runCoins: k.runCoins, on: k.on };
};
module.exports = async g => {
  const s = g.state;
  if (g.frame === Math.round(0.5 * g.fps)) await g.page.evaluate(() => [...document.querySelectorAll("button")].find(b => /^\W*(correr|run)\W*$/i.test(b.textContent.trim()))?.click());
  if (s.next && g.frame < s.next) return;
  const k = await g.page.evaluate(think); s.last = k; s.seen = g.frame;
  if (k.state === "over") { if (!s.over) { s.over = g.t; console.log("over at", g.t.toFixed(1), "s", JSON.stringify(s.log)); if (s.h) console.log(s.h.slice(-9).join("\n")); } if (g.t - s.over > 2) g.done(); return; }
  if (k.state !== "run") return;
  s.log = { t: +g.t.toFixed(1), dist: Math.round(k.dist), score: Math.round(k.score), coins: k.runCoins, sp: +k.sp.toFixed(1) };
  if (g.frame % (g.fps * 5) === 0) console.log(JSON.stringify(s.log), k.on);
  if (process.env.WHY) (s.h ||= []).push(`${g.t.toFixed(2)} lane${k.lane} y${k.y.toFixed(1)} g${+k.grounded} ` + k.L.map(l => `[h${l.hard > 999 ? "-" : l.hard.toFixed(0)} ${l.soft ? l.soft.kind[1] + l.soft.front.toFixed(0) : ""} ${l.side ? "S" : ""} r${l.ramp} c${l.coins.toFixed(1)}]`).join(" "));
  if (!k.settled && !k.jet) return;
  const tt = m => m / k.sp, rest = n => { s.next = g.frame + Math.ceil(n * g.fps); };
  const cur = k.L[k.lane], danger = tt(cur.hard);
  const safe = l => !k.L[l].side && tt(k.L[l].hard) > 0.75 && !(k.L[l].soft && tt(k.L[l].soft.front) < 0.55);
  const near = [k.lane - 1, k.lane + 1].filter(l => l >= 0 && l <= 2);
  const worth = l => Math.min(tt(k.L[l].hard), 2.2) * 3 + k.L[l].coins + k.L[l].ramp * 2.5 - (k.L[l].soft ? 0.6 : 0);
  const go = async l => { await g.swipe(l > k.lane ? 90 : -90, 0); };
  if ((danger < 1.0 && k.y < 2.2) || danger < 0.8) {
    const to = near.filter(safe).sort((a, b) => worth(b) - worth(a))[0] ?? near.filter(l => !k.L[l].side && k.L[l].hard > cur.hard)[0];
    if (to !== undefined) { await go(to); rest(0.16); return; }
  }
  if (cur.soft && k.grounded) {
    const t = tt(cur.soft.front);
    if (cur.soft.kind === "barrier" && t < 0.3) { await g.swipe(0, -90); rest(0.2); return; }
    if (cur.soft.kind === "beam" && t < 0.24) { await g.swipe(0, 90); rest(0.2); return; }
    if (t < 0.6) return;
  }
  if (k.grounded || k.jet) {
    const best = near.filter(l => k.jet || (safe(l) && k.y < 0.6)).sort((a, b) => worth(b) - worth(a))[0];
    if (best !== undefined && worth(best) > worth(k.lane) + 1.6) { await go(best); rest(0.4); }
  }
};
